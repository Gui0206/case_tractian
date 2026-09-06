"""Gate de regressão entre duas rodadas (H5): baseline × candidato, caso a caso.

Reconstrói as DUAS rodadas a partir dos traces com o avaliador ATUAL (mesmo gabarito,
mesmas camadas), para a comparação ser justa mesmo que o scorer tenha evoluído entre
as rodadas. Veredito pré-registrado (PROTOCOLO H5):
  - caso-alvo (`--focus`) ≥ `--focus-min` sucessos/N no candidato, E
  - nenhum caso passando→falhando (taxa por caso não cai), E
  - sub-escalonamento não piora.

Uso:
    python -m bancada.gate \\
        --baseline traces/exp04-google-gemini-3-8-flash-20260902/traces.jsonl \\
        --candidate traces/exp05-h5/traces.jsonl --focus case_tkt_exe_15 --focus-min 3
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .experiment import _rebuild_from_disk
from .regression import compare, prompt_fingerprint, snapshot


def run_gate(baseline_traces: Path, candidate_traces: Path, focus: str | None,
             focus_min: int, report_path: Path) -> tuple[bool, str]:
    base = _rebuild_from_disk(baseline_traces)
    cand = _rebuild_from_disk(candidate_traces)
    if not base.scores or not cand.scores:
        raise SystemExit("baseline ou candidato sem episódios avaliáveis")
    base_fp = base.traces[0].model + "|" + baseline_traces.parent.name
    snap_path = report_path.parent / "_baseline_reconstruido.json"
    snapshot(base, snap_path, fingerprint=base_fp, label="reconstruído com scorer atual")
    import json
    rep = compare(json.loads(snap_path.read_text()), cand,
                  candidate_fingerprint=prompt_fingerprint())

    lines = [rep.to_markdown(), ""]
    # Diagnóstico (NÃO altera o veredito): em cada caso regredido, quais camadas
    # reprovaram no candidato. Regressão só em L3 = fato obrigatório ausente no texto
    # (possível paráfrase); regressão em L1/L2/L4 = trajetória/ação/decisão mudou.
    if rep.regressed:
        lines += ["## Camadas das regressões (diagnóstico, não decisório)", ""]
        for r in rep.regressed:
            layers = sorted({l for s in cand.scores
                             if s.case_id == r["case_id"] and not s.passed
                             for l in s.failed_layers})
            so_l3 = layers == ["L3_evidencia"]
            lines.append(f"- `{r['case_id']}`: {', '.join(layers) or '—'}"
                         + (" — só L3: conferir se é paráfrase do fato obrigatório" if so_l3 else ""))
        lines.append("")
    focus_ok = True
    if focus:
        c, n = cand.successes_by_case().get(focus, (0, 0))
        b_c, b_n = base.successes_by_case().get(focus, (0, 0))
        focus_ok = c >= focus_min
        lines += [f"## Caso-alvo `{focus}`", "",
                  f"- baseline: {b_c}/{b_n} · candidato: **{c}/{n}** · critério: ≥ {focus_min}/{n} "
                  f"→ {'✅' if focus_ok else '❌'}", ""]
    verdict = rep.ok and focus_ok
    lines += ["## Veredito H5 (critério pré-registrado)", "",
              ("✅ **SUSTENTADA** — caso-alvo melhorou até o critério e nenhum caso regrediu; "
               "a mudança de skill entra." if verdict else
               "❌ **REFUTADA** — " + ("caso-alvo abaixo do critério; " if not focus_ok else "")
               + ("regressão em outro(s) caso(s); " if rep.regressed else "")
               + ("sub-escalonamento piorou; " if rep.missed_escalation_delta > 0 else "")
               + "a mudança NÃO entra como está."), "",
              f"- pass@1: {base.pass_at_1():.0%} → {cand.pass_at_1():.0%} "
              f"({rep.pass_at_1_delta:+.1%}) · episódios {len(base.scores)} → {len(cand.scores)}",
              f"- baseline: `{baseline_traces}` · candidato: `{candidate_traces}` "
              f"(fingerprint {prompt_fingerprint()})"]
    report_path.parent.mkdir(parents=True, exist_ok=True)
    text = "\n".join(lines) + "\n"
    report_path.write_text(text)
    return verdict, text


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--baseline", required=True)
    ap.add_argument("--candidate", required=True)
    ap.add_argument("--focus", default=None, help="case_id alvo da mudança")
    ap.add_argument("--focus-min", type=int, default=3)
    ap.add_argument("--report", default="reports/experimento-05-h5.md")
    args = ap.parse_args(argv)
    ok, text = run_gate(Path(args.baseline), Path(args.candidate), args.focus,
                        args.focus_min, Path(args.report))
    print(text)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
