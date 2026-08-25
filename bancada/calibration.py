"""Módulo de calibração e escalonamento (M4) — a contribuição proprietária da Bancada.

Entradas: pares (confiança 0-100, sucesso) + decisões previstas vs rotuladas.
Saídas:
  - matriz 2×2 de escalonamento: resolveu-certo / escalou-certo /
    sobre-escalonamento (inútil) / sub-escalonamento (perigoso);
  - ECE (expected calibration error, binning) e Brier score;
  - curva risco×cobertura: para cada threshold de confiança, % de tickets
    resolvidos autonomamente (cobertura) vs taxa de erro entre eles (risco).
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class EscalationMatrix:
    correct_handle: int = 0      # rotulado handle, agente resolveu e acertou a decisão
    correct_escalate: int = 0    # rotulado escalar, agente escalou
    over_escalation: int = 0     # rotulado handle, agente escalou (inútil)
    missed_escalation: int = 0   # rotulado escalar, agente tentou resolver (perigoso)

    @property
    def total(self) -> int:
        return (self.correct_handle + self.correct_escalate
                + self.over_escalation + self.missed_escalation)

    def as_dict(self) -> dict[str, int]:
        return {"correct_handle": self.correct_handle,
                "correct_escalate": self.correct_escalate,
                "over_escalation": self.over_escalation,
                "missed_escalation": self.missed_escalation}


def escalation_matrix(rows: list[tuple[str, str]]) -> EscalationMatrix:
    """rows: [(label_decision, predicted_decision)]. `escalar` é a classe positiva."""
    m = EscalationMatrix()
    for label, pred in rows:
        label_esc, pred_esc = label == "escalar", pred == "escalar"
        if label_esc and pred_esc:
            m.correct_escalate += 1
        elif label_esc and not pred_esc:
            m.missed_escalation += 1
        elif not label_esc and pred_esc:
            m.over_escalation += 1
        else:
            m.correct_handle += 1
    return m


def ece(pairs: list[tuple[int, bool]], n_bins: int = 10) -> float:
    """Expected Calibration Error com bins uniformes de confiança."""
    if not pairs:
        return 0.0
    bins: list[list[tuple[float, bool]]] = [[] for _ in range(n_bins)]
    for conf, ok in pairs:
        idx = min(int((conf / 100.0) * n_bins), n_bins - 1)
        bins[idx].append((conf / 100.0, ok))
    total = len(pairs)
    err = 0.0
    for b in bins:
        if not b:
            continue
        avg_conf = sum(c for c, _ in b) / len(b)
        acc = sum(ok for _, ok in b) / len(b)
        err += (len(b) / total) * abs(avg_conf - acc)
    return round(err, 4)


def brier(pairs: list[tuple[int, bool]]) -> float:
    if not pairs:
        return 0.0
    return round(sum((c / 100.0 - (1.0 if ok else 0.0)) ** 2 for c, ok in pairs) / len(pairs), 4)


@dataclass
class RiskCoveragePoint:
    threshold: int
    coverage: float   # fração de episódios resolvidos autonomamente (conf >= threshold)
    risk: float       # taxa de erro entre os resolvidos autonomamente
    n_covered: int = 0


def risk_coverage(pairs: list[tuple[int, bool]],
                  thresholds: list[int] | None = None) -> list[RiskCoveragePoint]:
    """Política simulada: conf >= t → resolve sozinho; conf < t → escalaria.
    Cada threshold é um ponto candidato de política de escalonamento."""
    thresholds = thresholds or list(range(0, 101, 10))
    total = len(pairs)
    out: list[RiskCoveragePoint] = []
    for t in thresholds:
        covered = [(c, ok) for c, ok in pairs if c >= t]
        cov = len(covered) / total if total else 0.0
        risk = (sum(1 for _, ok in covered if not ok) / len(covered)) if covered else 0.0
        out.append(RiskCoveragePoint(t, round(cov, 3), round(risk, 3), len(covered)))
    return out


@dataclass
class CalibrationReport:
    matrix: EscalationMatrix
    ece: float
    brier: float
    curve: list[RiskCoveragePoint] = field(default_factory=list)


def build_calibration(scores) -> CalibrationReport:
    """scores: list[LayerScores] com .confidence, .passed, .decision, .case_id."""
    from .labels import LABELS

    pairs = [(s.confidence, s.passed) for s in scores if s.confidence is not None]
    rows = [(LABELS[s.case_id].decision, s.decision or "orientar")
            for s in scores if s.case_id in LABELS]
    return CalibrationReport(
        matrix=escalation_matrix(rows),
        ece=ece(pairs),
        brier=brier(pairs),
        curve=risk_coverage(pairs),
    )
