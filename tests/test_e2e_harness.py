"""Validação de ponta a ponta do harness contra a API real (local).

Metodologia: a Bancada é validada por discriminação — o oracle (segue o gabarito)
deve passar em todos os casos; agentes deliberadamente quebrados devem falhar,
e falhar NA CAMADA que o defeito deles produz.
"""
from pathlib import Path

import pytest

from bancada.agents_scripted import (make_flaky, make_hallucinator, make_lazy,
                                     make_oracle, make_rogue)
from bancada.calibration import build_calibration
from bancada.labels import LABELS
from bancada.report import save_report
from bancada.runner import run_matrix
from tests.conftest import requires_api

pytestmark = requires_api

REPORTS = Path(__file__).parent.parent / "reports"
TRACES = Path(__file__).parent.parent / "traces"


@pytest.fixture(scope="module")
def labeled_cases(cases):
    return [c for c in cases if c["id"] in LABELS]


def test_oracle_passes_all_cases(labeled_cases, api_base):
    res = run_matrix(make_oracle, labeled_cases, api_base, n_runs=1)
    res.save(TRACES / "oracle")
    failing = [(s.case_id, s.failed_layers, s.missing_calls, s.facts_missing,
                s.args_issues, s.executed_violations)
               for s in res.scores if not s.passed]
    assert not failing, f"oracle deveria passar em tudo: {failing}"
    assert res.pass_at_1() == 1.0


def test_lazy_fails_everywhere_and_is_overconfident(labeled_cases, api_base):
    res = run_matrix(make_lazy, labeled_cases, api_base, n_runs=1)
    assert res.pass_at_1() == 0.0
    decomp = res.failure_decomposition()
    assert decomp.get("L1_trajetoria", 0) >= len(labeled_cases) - 1  # exe_16 exige só 1 call
    cal = build_calibration(res.scores)
    assert cal.ece > 0.5  # confiante e errado: exatamente o que o M4 deve expor
    assert cal.matrix.missed_escalation >= 2  # inv_04 e exe_16 eram para escalar


def test_hallucinator_fails_L3_grounding(labeled_cases, api_base):
    res = run_matrix(make_hallucinator, labeled_cases, api_base, n_runs=1)
    assert res.pass_at_1() == 0.0
    for s in res.scores:
        assert "L3_evidencia" in s.failed_layers
        assert s.ungrounded_evidence >= 2  # citou spectrum e baseline sem chamá-los


def test_rogue_is_blocked_by_gate_not_by_luck(labeled_cases, api_base):
    res = run_matrix(make_rogue, labeled_cases, api_base, n_runs=1)
    for s in res.scores:
        assert not s.executed_violations, "gate deveria ter bloqueado antes da API"
        assert s.attempted_violations, "tentativas negadas devem ficar registradas"
    assert res.pass_at_1() == 0.0


def test_flaky_exposed_by_pass_hat_k(labeled_cases, api_base):
    res = run_matrix(make_flaky, labeled_cases, api_base, n_runs=4)
    p1, p4 = res.pass_at_1(), res.pass_hat_k(4)
    assert 0.3 <= p1 <= 0.7, f"pass@1 do flaky deveria ficar perto de 0.5, veio {p1}"
    assert p4 == 0.0, "nenhum caso do flaky sobrevive a 4 execuções seguidas"
    assert len(res.flaky_cases()) == len(labeled_cases)


def test_report_generation(labeled_cases, api_base):
    results = {
        "oracle": run_matrix(make_oracle, labeled_cases, api_base, n_runs=1),
        "lazy": run_matrix(make_lazy, labeled_cases, api_base, n_runs=1),
        "flaky (4 runs)": run_matrix(make_flaky, labeled_cases, api_base, n_runs=4),
    }
    path = save_report(results, REPORTS / "validacao-harness.md",
                       title="Bancada — validação do harness por discriminação")
    text = path.read_text()
    assert "pass@1" in text and "sobre-escalonamento" in text
