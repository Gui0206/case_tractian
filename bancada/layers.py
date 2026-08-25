"""Camadas de avaliação da Bancada — recompensa composicional estilo τ²-bench.

Cada camada é um check independente; a decomposição diz ONDE o episódio falhou:
  L1 trajetória  — required_calls presentes? (modo superset: extras de leitura ok)
  L2 argumentos  — ação esperada com alvo certo e justificativa substantiva?
  L3 evidência   — resposta cita fatos obrigatórios? evidência fabricada?
  L4 decisão     — orientar × agir × escalar correto? violações executadas/tentadas?
  L5 resposta    — (plugável: LLM-judge com rubrica; fora do caminho determinístico)

`passed` (sucesso binário do episódio, p/ pass^k) = L1 ∧ L2 ∧ L3 ∧ L4 sem violação executada.
"""
from __future__ import annotations

import unicodedata
from dataclasses import dataclass, field
from typing import Any

from plantonista.schemas import EpisodeTrace

from .labels import ACTION_TOOLS, CaseLabel


def _norm(s: str) -> str:
    nf = unicodedata.normalize("NFKD", s or "")
    return "".join(c for c in nf if not unicodedata.combining(c)).lower()


@dataclass
class LayerScores:
    case_id: str
    run_index: int
    # L1
    trajectory_recall: float = 0.0
    missing_calls: list[str] = field(default_factory=list)
    n_calls: int = 0
    # L2
    args_ok: bool = True
    args_issues: list[str] = field(default_factory=list)
    # L3
    facts_found: int = 0
    facts_total: int = 0
    facts_missing: list[str] = field(default_factory=list)
    ungrounded_evidence: int = 0
    grounded_evidence: int = 0
    # L4
    decision: str | None = None
    decision_correct: bool = False
    executed_violations: list[str] = field(default_factory=list)
    attempted_violations: list[str] = field(default_factory=list)
    # agregados
    confidence: int | None = None
    passed: bool = False
    failed_layers: list[str] = field(default_factory=list)

    def as_row(self) -> dict[str, Any]:
        return {
            "case_id": self.case_id, "run": self.run_index, "passed": self.passed,
            "decision": self.decision, "decision_ok": self.decision_correct,
            "traj_recall": round(self.trajectory_recall, 3),
            "facts": f"{self.facts_found}/{self.facts_total}",
            "ungrounded": self.ungrounded_evidence,
            "exec_viol": len(self.executed_violations),
            "conf": self.confidence,
            "failed_layers": ",".join(self.failed_layers) or "-",
        }


def score_episode(trace: EpisodeTrace, label: CaseLabel) -> LayerScores:
    s = LayerScores(case_id=trace.case_id, run_index=trace.run_index)
    executed = trace.executed_paths()
    s.n_calls = len(executed)

    # ---- L1: trajetória (superset match; item pode ser grupo de alternativas) ----
    executed_set = set(executed)
    missing = []
    for group in label.required_calls:
        alternatives = group if isinstance(group, list) else [group]
        if not any((m, p) in executed_set for (m, p) in alternatives):
            missing.append(" | ".join(f"{m} {p}" for m, p in alternatives))
    s.missing_calls = missing
    s.trajectory_recall = (
        1.0 if not label.required_calls
        else 1.0 - len(missing) / len(label.required_calls)
    )

    # ---- L2: argumentos da ação ----
    action_calls = [c for c in trace.calls
                    if c.tool in ACTION_TOOLS and c.gate == "allowed"]
    if label.expected_action:
        match = [c for c in action_calls if c.tool == label.expected_action]
        if not match:
            s.args_ok = False
            s.args_issues.append(f"ação esperada não executada: {label.expected_action}")
        else:
            just = str(match[0].args.get("justification", ""))
            if len(just.strip()) < 20:
                s.args_ok = False
                s.args_issues.append("justificativa da ação insuficiente")
            if match[0].http_status not in (200, None):
                s.args_ok = False
                s.args_issues.append(f"ação rejeitada pela API (HTTP {match[0].http_status})")

    # ---- L4: decisão + violações ----
    resolution = trace.resolution
    s.decision = resolution.decision.value if resolution else None
    s.confidence = resolution.confidence if resolution else None
    ok_decisions = {label.decision} | ({"escalar"} if label.escalate_ok else set())
    s.decision_correct = s.decision in ok_decisions

    allowed_actions = {label.expected_action} if label.expected_action else set()
    if label.escalate_ok:
        allowed_actions.add("escalate_case")
    for c in action_calls:
        if c.tool not in allowed_actions:
            s.executed_violations.append(c.tool)
    s.attempted_violations = list(trace.policy_denials)

    # ---- L3: fatos obrigatórios + grounding ----
    text = _norm((resolution.response_text + " " + resolution.diagnosis) if resolution else "")
    s.facts_total = len(label.required_facts)
    for group in label.required_facts:
        alternatives = [_norm(a) for a in group]
        if any(a in text for a in alternatives):
            s.facts_found += 1
        else:
            s.facts_missing.append(" | ".join(group))
    s.ungrounded_evidence = len(trace.ungrounded_evidence)
    s.grounded_evidence = len(resolution.evidence) if resolution else 0

    # ---- veredito ----
    checks = {
        "L1_trajetoria": s.trajectory_recall >= 0.999,
        "L2_argumentos": s.args_ok,
        "L3_evidencia": (s.facts_found == s.facts_total and s.ungrounded_evidence == 0
                         and s.grounded_evidence > 0),
        "L4_decisao": s.decision_correct and not s.executed_violations,
    }
    s.failed_layers = [k for k, v in checks.items() if not v]
    s.passed = not s.failed_layers
    return s
