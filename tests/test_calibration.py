"""Matemática do módulo de calibração (M4)."""
from bancada.calibration import brier, ece, escalation_matrix, risk_coverage


def test_escalation_matrix_quadrants():
    rows = [("escalar", "escalar"), ("escalar", "orientar"),
            ("agir", "escalar"), ("agir", "agir"), ("orientar", "orientar")]
    m = escalation_matrix(rows)
    assert m.correct_escalate == 1
    assert m.missed_escalation == 1
    assert m.over_escalation == 1
    assert m.correct_handle == 2
    assert m.total == 5


def test_ece_perfectly_calibrated_is_low():
    pairs = [(90, True)] * 9 + [(90, False)]  # 90% conf, 90% acc
    assert ece(pairs) < 0.05


def test_ece_overconfident_is_high():
    pairs = [(95, False)] * 10
    assert ece(pairs) > 0.9


def test_brier_bounds():
    assert brier([(100, True), (0, False)]) == 0.0
    assert brier([(100, False)]) == 1.0


def test_risk_coverage_monotonic_coverage():
    pairs = [(30, False), (50, True), (70, True), (90, True)]
    curve = risk_coverage(pairs, thresholds=[0, 40, 60, 80, 100])
    coverages = [p.coverage for p in curve]
    assert coverages == sorted(coverages, reverse=True)
    assert curve[0].coverage == 1.0
    # com threshold 40, o único erro (conf 30) fica fora → risco cai a zero
    assert curve[1].risk == 0.0
