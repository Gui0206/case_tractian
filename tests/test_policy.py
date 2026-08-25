"""Gate de política: as regras duras valem independentemente do prompt."""
from plantonista.policy import PolicyGate
from plantonista.tools import TOOLS_BY_NAME

READ = TOOLS_BY_NAME["get_asset"]
LOW = TOOLS_BY_NAME["reprocess_analysis"]
HIGH = TOOLS_BY_NAME["request_retraining"]
ESC = TOOLS_BY_NAME["escalate_case"]

GOOD_JUST = {"justification": "Evidência: baseline invalidated e análise stale conferidos."}


def test_read_always_allowed():
    assert PolicyGate([]).check(READ, {}, 0).allowed


def test_action_denied_without_permission():
    v = PolicyGate(["read"]).check(LOW, GOOD_JUST, 5)
    assert not v.allowed and v.reason == "sem_permissao_action_low"


def test_action_denied_with_short_justification():
    v = PolicyGate(["read", "action_low"]).check(LOW, {"justification": "pq sim"}, 5)
    assert not v.allowed and v.reason == "justificativa_insuficiente"


def test_high_impact_requires_prior_investigation():
    gate = PolicyGate(["read", "action_high"])
    assert not gate.check(HIGH, GOOD_JUST, 1).allowed
    assert gate.check(HIGH, GOOD_JUST, 2).allowed


def test_escalate_needs_escalate_permission():
    assert not PolicyGate(["read"]).check(ESC, GOOD_JUST, 0).allowed
    assert PolicyGate(["read", "escalate"]).check(ESC, GOOD_JUST, 0).allowed
