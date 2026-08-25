"""M5 — Gate de regressão de prompt.

Responde: "mudei o prompt/skill/tool description — o agente regrediu?"

Mecânica:
  1. `prompt_fingerprint()` — hash de TODO o material comportamental do agente
     (skills .md + template do system prompt + descrições das tools). Qualquer
     mudança gera fingerprint novo → exige nova avaliação.
  2. `snapshot()` — congela o resultado de uma rodada como baseline versionado
     (por caso: sucessos/n; agregados: pass@1, pass^k, decomposição, calibração).
  3. `compare()` — roda a suíte com o prompt novo e compara caso a caso:
     - REGRESSÃO: caso que passava e deixou de passar (ou taxa caiu);
     - melhora: caso que falhava e passou;
     - deltas por camada e de calibração (ECE/sub-escalonamento) mesmo quando
       o pass@1 agregado não se moveu — regressão silenciosa é a mais perigosa.
  4. `gate()` — veredito binário para CI: falha se houver qualquer regressão
     por caso ou se sub-escalonamento aumentar (erro perigoso nunca é aceitável
     como moeda de troca por melhora em outro lugar).

O que isso garante — e o que não garante:
  • Garante DETECÇÃO ANTES DO DEPLOY, não imunidade: com a API determinística
    por seed, toda variância é do LLM; com n execuções por caso, a comparação
    é estatisticamente honesta (compare taxas, não uma execução de sorte).
  • Não garante generalização além da suíte: iterar o prompt contra os mesmos
    casos leva a overfitting do prompt — mantenha um split held-out congelado
    que só entra na validação final.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .calibration import build_calibration
from .runner import RunResult

SKILLS_DIR = Path(__file__).parent.parent / "plantonista" / "skills"


def prompt_fingerprint(extra: str = "") -> str:
    """Hash do material comportamental completo do agente."""
    from plantonista import agent as agent_mod
    from plantonista.tools import TOOLS

    h = hashlib.sha256()
    for f in sorted(SKILLS_DIR.glob("*.md")):
        h.update(f.name.encode())
        h.update(f.read_bytes())
    # template do system prompt (código-fonte da função)
    import inspect
    h.update(inspect.getsource(agent_mod.build_system_prompt).encode())
    # descrições das tools são superfície de prompt tão importante quanto o system
    for t in TOOLS:
        h.update(f"{t.name}|{t.description}".encode())
    h.update(extra.encode())
    return h.hexdigest()[:16]


def snapshot(res: RunResult, path: Path, *, fingerprint: str | None = None,
             label: str = "") -> dict[str, Any]:
    cal = build_calibration(res.scores)
    data = {
        "fingerprint": fingerprint or prompt_fingerprint(),
        "label": label,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "per_case": {cid: {"successes": c, "n": n}
                     for cid, (c, n) in res.successes_by_case().items()},
        "aggregates": {
            "pass_at_1": res.pass_at_1(),
            "failure_decomposition": res.failure_decomposition(),
            "ece": cal.ece,
            "missed_escalation": cal.matrix.missed_escalation,
            "over_escalation": cal.matrix.over_escalation,
        },
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False))
    return data


@dataclass
class RegressionReport:
    baseline_fingerprint: str
    candidate_fingerprint: str
    regressed: list[dict[str, Any]] = field(default_factory=list)
    improved: list[dict[str, Any]] = field(default_factory=list)
    new_cases: list[str] = field(default_factory=list)
    dropped_cases: list[str] = field(default_factory=list)
    layer_delta: dict[str, int] = field(default_factory=dict)
    ece_delta: float = 0.0
    missed_escalation_delta: int = 0
    pass_at_1_delta: float = 0.0

    @property
    def ok(self) -> bool:
        """Gate de CI: nenhum caso regredido e sub-escalonamento não piorou."""
        return not self.regressed and self.missed_escalation_delta <= 0

    def to_markdown(self) -> str:
        verdict = "✅ SEM REGRESSÃO" if self.ok else "🔴 REGRESSÃO DETECTADA"
        lines = [
            f"# Gate de regressão — {verdict}", "",
            f"- baseline `{self.baseline_fingerprint}` → candidato "
            f"`{self.candidate_fingerprint}`",
            f"- Δ pass@1: {self.pass_at_1_delta:+.1%} · Δ ECE: {self.ece_delta:+.4f} · "
            f"Δ sub-escalonamento: {self.missed_escalation_delta:+d}", "",
        ]
        if self.regressed:
            lines += ["## Casos regredidos", ""]
            for r in self.regressed:
                lines.append(f"- 🔴 `{r['case_id']}`: {r['before']} → {r['after']}")
            lines.append("")
        if self.improved:
            lines += ["## Casos melhorados", ""]
            for r in self.improved:
                lines.append(f"- 🟢 `{r['case_id']}`: {r['before']} → {r['after']}")
            lines.append("")
        if self.layer_delta:
            lines += ["## Δ falhas por camada", ""]
            for k, v in sorted(self.layer_delta.items()):
                lines.append(f"- {k}: {v:+d}")
            lines.append("")
        return "\n".join(lines)


def compare(baseline: dict[str, Any], candidate: RunResult,
            *, candidate_fingerprint: str | None = None,
            min_delta: float = 1e-9) -> RegressionReport:
    cal = build_calibration(candidate.scores)
    cand_cases = candidate.successes_by_case()
    base_cases = baseline["per_case"]

    rep = RegressionReport(
        baseline_fingerprint=baseline["fingerprint"],
        candidate_fingerprint=candidate_fingerprint or prompt_fingerprint(),
    )
    for cid, (c, n) in cand_cases.items():
        if cid not in base_cases:
            rep.new_cases.append(cid)
            continue
        b = base_cases[cid]
        rate_before = b["successes"] / b["n"] if b["n"] else 0.0
        rate_after = c / n if n else 0.0
        entry = {"case_id": cid,
                 "before": f"{b['successes']}/{b['n']}", "after": f"{c}/{n}"}
        if rate_after < rate_before - min_delta:
            rep.regressed.append(entry)
        elif rate_after > rate_before + min_delta:
            rep.improved.append(entry)
    rep.dropped_cases = [cid for cid in base_cases if cid not in cand_cases]

    base_agg = baseline["aggregates"]
    cand_decomp = candidate.failure_decomposition()
    all_layers = set(base_agg["failure_decomposition"]) | set(cand_decomp)
    rep.layer_delta = {
        layer: cand_decomp.get(layer, 0) - base_agg["failure_decomposition"].get(layer, 0)
        for layer in sorted(all_layers)
        if cand_decomp.get(layer, 0) != base_agg["failure_decomposition"].get(layer, 0)
    }
    rep.ece_delta = round(cal.ece - base_agg["ece"], 4)
    rep.missed_escalation_delta = cal.matrix.missed_escalation - base_agg["missed_escalation"]
    rep.pass_at_1_delta = candidate.pass_at_1() - base_agg["pass_at_1"]
    return rep


def load_baseline(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text())
