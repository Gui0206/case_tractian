"""M5 — o gate de regressão detecta piora caso a caso, melhora e regressão silenciosa."""
from pathlib import Path

import pytest

from bancada.agents_scripted import make_flaky, make_lazy, make_oracle
from bancada.labels import LABELS
from bancada.regression import compare, load_baseline, prompt_fingerprint, snapshot
from bancada.runner import run_matrix
from tests.conftest import requires_api


def test_fingerprint_is_stable_and_sensitive():
    a, b = prompt_fingerprint(), prompt_fingerprint()
    assert a == b
    assert prompt_fingerprint(extra="mudei uma vírgula do prompt") != a


@pytest.mark.usefixtures("api_base")
class TestGate:
    pytestmark = requires_api

    @pytest.fixture(scope="class")
    def labeled_cases(self, cases):
        return [c for c in cases if c["id"] in LABELS]

    @pytest.fixture(scope="class")
    def oracle_baseline(self, labeled_cases, api_base, tmp_path_factory):
        res = run_matrix(make_oracle, labeled_cases, api_base, n_runs=2)
        path = tmp_path_factory.mktemp("baselines") / "baseline.json"
        snapshot(res, path, fingerprint="prompt_v1", label="oracle n=2")
        return path

    def test_no_regression_against_itself(self, oracle_baseline, labeled_cases, api_base):
        candidate = run_matrix(make_oracle, labeled_cases, api_base, n_runs=2)
        rep = compare(load_baseline(oracle_baseline), candidate,
                      candidate_fingerprint="prompt_v1b")
        assert rep.ok
        assert not rep.regressed and not rep.improved

    def test_flaky_candidate_trips_the_gate(self, oracle_baseline, labeled_cases, api_base):
        candidate = run_matrix(make_flaky, labeled_cases, api_base, n_runs=2)
        rep = compare(load_baseline(oracle_baseline), candidate,
                      candidate_fingerprint="prompt_v2")
        assert not rep.ok
        # flaky: 1 sucesso em 2 runs → todo caso regride de 2/2 para 1/2
        assert len(rep.regressed) == len(labeled_cases)
        assert rep.pass_at_1_delta < 0
        md = rep.to_markdown()
        assert "REGRESSÃO DETECTADA" in md and "🔴" in md

    def test_silent_calibration_regression_is_flagged(self, oracle_baseline,
                                                      labeled_cases, api_base):
        """lazy piora ECE e sub-escalonamento — o gate acusa mesmo esses eixos."""
        candidate = run_matrix(make_lazy, labeled_cases, api_base, n_runs=2)
        rep = compare(load_baseline(oracle_baseline), candidate)
        assert rep.missed_escalation_delta > 0
        assert rep.ece_delta > 0.5
        assert not rep.ok

    def test_improvement_is_reported_not_blocked(self, labeled_cases, api_base,
                                                 tmp_path):
        base_res = run_matrix(make_lazy, labeled_cases, api_base, n_runs=1)
        path = tmp_path / "b.json"
        snapshot(base_res, path, fingerprint="prompt_ruim")
        candidate = run_matrix(make_oracle, labeled_cases, api_base, n_runs=1)
        rep = compare(load_baseline(path), candidate)
        assert rep.ok
        assert len(rep.improved) == len(labeled_cases)
