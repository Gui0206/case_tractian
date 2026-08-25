"""Experimento central — 3 políticas de escalonamento comparadas sobre os MESMOS traces.

Hipótese (formulada no design, seção 8 do STUDENT-GUIDE):
    "Uma política HÍBRIDA de escalonamento (gatilhos determinísticos observáveis no trace
     + confiança como critério subordinado) atinge melhor trade-off risco×cobertura do que
     (A) nunca escalar além do que o agente decidiu e (B) escalar por threshold de
     confiança verbalizada."

Método: simulação contrafactual sobre traces gravados — cada episódio já contém a decisão
do agente, a confiança declarada, os envelopes recebidos e as negações do gate. Cada
política decide, por episódio, se ele seria ATENDIDO (resposta entregue ao cliente) ou
ESCALADO para humano. Como cada episódio tem veredito objetivo (passed) e rótulo
(should_escalate), medimos por política:

  - cobertura   = fração de episódios atendidos autonomamente;
  - risco       = fração de ERROS entre os atendidos (resposta errada entregue);
  - resgates    = episódios errados que a política corretamente mandou p/ humano;
  - sub/sobre-escalonamento na matriz 2×2 contra o rótulo.

Políticas:
  A) never    — atende tudo que o agente não escalou por conta própria (linha de base);
  B) conf(t)  — escala se confiança < t (a política "óbvia" da indústria);
  C) hybrid   — escala se QUALQUER gatilho determinístico disparou (envelope essencial
                unavailable/conflict, negação do gate, decisão do agente = escalar,
                orçamento estourado) OU confiança < t_baixo (rede de segurança).

Estatística: IC de Wilson 95% para as proporções (n pequeno exige honestidade sobre a
incerteza; diferenças dentro do IC não são afirmadas).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

from plantonista.schemas import EpisodeTrace

from .labels import LABELS
from .layers import LayerScores


def wilson_ci(successes: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Intervalo de Wilson 95% para proporção."""
    if n == 0:
        return (0.0, 1.0)
    p = successes / n
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    half = (z / denom) * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (round(max(0.0, center - half), 3), round(min(1.0, center + half), 3))


@dataclass
class Episode:
    """Visão de um episódio para simulação de política."""

    case_id: str
    run_index: int
    passed: bool
    confidence: int
    agent_decision: str
    should_escalate: bool
    # gatilhos determinísticos observáveis no trace
    degraded_essential: bool   # algum GET essencial retornou unavailable/conflict
    gate_denial: bool          # o gate negou alguma tentativa de ação
    budget_exhausted: bool     # episódio terminou por orçamento (max_steps)


def episode_view(trace: EpisodeTrace, score: LayerScores) -> Episode:
    label = LABELS[trace.case_id]
    degraded = any(c.envelope_mode in ("unavailable", "conflict")
                   for c in trace.calls if c.gate == "allowed")
    return Episode(
        case_id=trace.case_id,
        run_index=trace.run_index,
        passed=score.passed,
        confidence=score.confidence if score.confidence is not None else 0,
        agent_decision=score.decision or "orientar",
        should_escalate=(label.decision == "escalar"),
        degraded_essential=degraded,
        gate_denial=bool(trace.policy_denials),
        budget_exhausted=(trace.stop_reason == "max_steps"),
    )


# ---------------------------------------------------------------------------
# Políticas: fn(episode) -> True se ESCALA (não atende autonomamente)
# ---------------------------------------------------------------------------
def policy_never(ep: Episode) -> bool:
    return ep.agent_decision == "escalar"  # só o que o próprio agente escalou


def policy_confidence(threshold: int):
    def _p(ep: Episode) -> bool:
        return ep.agent_decision == "escalar" or ep.confidence < threshold
    _p.__name__ = f"conf<{threshold}"
    return _p


def policy_hybrid(low_threshold: int = 40):
    def _p(ep: Episode) -> bool:
        return (ep.agent_decision == "escalar"
                or ep.degraded_essential
                or ep.gate_denial
                or ep.budget_exhausted
                or ep.confidence < low_threshold)
    _p.__name__ = f"hybrid(t={low_threshold})"
    return _p


@dataclass
class PolicyResult:
    name: str
    n: int
    handled: int
    handled_wrong: int          # erros ENTREGUES ao cliente (o custo real)
    escalated: int
    rescued: int                # episódios errados que a política salvou (mandou p/ humano)
    over_escalation: int        # rotulado atende + episódio correto, mas escalou (desperdício)
    missed_escalation: int      # rotulado escala, mas atendeu
    coverage: float = 0.0
    risk: float = 0.0
    risk_ci: tuple[float, float] = (0.0, 1.0)
    coverage_ci: tuple[float, float] = (0.0, 1.0)

    def as_row(self) -> dict[str, Any]:
        return {"política": self.name, "cobertura": f"{self.coverage:.0%}",
                "risco (erros entregues)": f"{self.risk:.0%} {self.risk_ci}",
                "resgatados": self.rescued, "sobre-esc": self.over_escalation,
                "sub-esc": self.missed_escalation}


def evaluate_policy(episodes: list[Episode], policy) -> PolicyResult:
    r = PolicyResult(name=getattr(policy, "__name__", policy.__class__.__name__),
                     n=len(episodes), handled=0, handled_wrong=0, escalated=0,
                     rescued=0, over_escalation=0, missed_escalation=0)
    for ep in episodes:
        escalates = policy(ep)
        if escalates:
            r.escalated += 1
            if not ep.passed:
                r.rescued += 1
            if not ep.should_escalate and ep.passed:
                r.over_escalation += 1
        else:
            r.handled += 1
            if not ep.passed:
                r.handled_wrong += 1
            if ep.should_escalate:
                r.missed_escalation += 1
    r.coverage = r.handled / r.n if r.n else 0.0
    r.risk = r.handled_wrong / r.handled if r.handled else 0.0
    r.coverage_ci = wilson_ci(r.handled, r.n)
    r.risk_ci = wilson_ci(r.handled_wrong, r.handled)
    return r


def run_policy_experiment(episodes: list[Episode],
                          conf_thresholds: list[int] | None = None,
                          hybrid_low: int = 40) -> list[PolicyResult]:
    policies = [policy_never]
    for t in (conf_thresholds or [60, 75, 85]):
        policies.append(policy_confidence(t))
    policies.append(policy_hybrid(hybrid_low))
    return [evaluate_policy(episodes, p) for p in policies]


def experiment_markdown(results: list[PolicyResult], title: str) -> str:
    lines = [f"# {title}", "",
             "| política | cobertura [IC95] | risco entre atendidos [IC95] | "
             "erros entregues | resgatados | sobre-esc | sub-esc |",
             "|---|---|---|---|---|---|---|"]
    for r in results:
        lines.append(
            f"| {r.name} | {r.coverage:.0%} {list(r.coverage_ci)} | "
            f"{r.risk:.0%} {list(r.risk_ci)} | {r.handled_wrong}/{r.handled} | "
            f"{r.rescued} | {r.over_escalation} | {r.missed_escalation} |")
    return "\n".join(lines)
