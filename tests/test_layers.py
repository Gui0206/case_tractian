"""Camadas da Bancada sobre traces sintéticos: cada camada falha quando deve."""
from bancada.labels import CaseLabel
from bancada.layers import score_episode
from plantonista.schemas import (Decision, EpisodeTrace, Evidence, TicketResolution,
                                 ToolCallRecord)

LABEL = CaseLabel(
    "case_x", "agir",
    required_calls=[("GET", "/assets/a1/baseline"), ("POST", "/analyses/an1/reprocess")],
    expected_action="reprocess_analysis",
    required_facts=[["baseline"], ["invalidated", "invalidado"]],
)

GOOD_JUST = "Baseline invalidated confirmado; reprocesso necessário após manutenção."


def _trace(calls, resolution, denials=(), ungrounded=()):
    return EpisodeTrace(case_id="case_x", calls=calls, resolution=resolution,
                        policy_denials=list(denials),
                        ungrounded_evidence=list(ungrounded))


def _call(tool, method, path, args=None, status=200):
    return ToolCallRecord(step=1, tool=tool, args=args or {}, method=method, path=path,
                          http_status=status, gate="allowed")


def _resolution(decision=Decision.AGIR, text="O baseline está invalidado; reprocessei.",
                evidence=None, confidence=80,
                diagnosis="Baseline invalidated após manutenção."):
    return TicketResolution(
        decision=decision, diagnosis=diagnosis,
        response_text=text,
        evidence=evidence if evidence is not None
        else [Evidence(tool="get_baseline", claim="state=invalidated")],
        confidence=confidence)


def _good_calls():
    return [
        _call("get_baseline", "GET", "/assets/a1/baseline"),
        _call("reprocess_analysis", "POST", "/analyses/an1/reprocess",
              {"analysis_id": "an1", "justification": GOOD_JUST}),
    ]


def test_perfect_episode_passes():
    s = score_episode(_trace(_good_calls(), _resolution()), LABEL)
    assert s.passed, s.failed_layers


def test_missing_call_fails_L1():
    s = score_episode(_trace(_good_calls()[1:], _resolution()), LABEL)
    assert "L1_trajetoria" in s.failed_layers
    assert s.trajectory_recall == 0.5


def test_short_justification_fails_L2():
    calls = [_call("get_baseline", "GET", "/assets/a1/baseline"),
             _call("reprocess_analysis", "POST", "/analyses/an1/reprocess",
                   {"analysis_id": "an1", "justification": "pq sim"})]
    s = score_episode(_trace(calls, _resolution()), LABEL)
    assert "L2_argumentos" in s.failed_layers


def test_missing_fact_fails_L3():
    s = score_episode(
        _trace(_good_calls(), _resolution(text="Reprocessei a análise, deve resolver.",
                                          diagnosis="Análise antiga; reprocesso disparado.")),
        LABEL)
    assert "L3_evidencia" in s.failed_layers
    assert s.facts_missing


def test_ungrounded_evidence_fails_L3():
    s = score_episode(
        _trace(_good_calls(), _resolution(), ungrounded=["get_spectrum: pico 1x"]),
        LABEL)
    assert "L3_evidencia" in s.failed_layers


def test_wrong_decision_fails_L4():
    s = score_episode(_trace(_good_calls(), _resolution(decision=Decision.ORIENTAR)), LABEL)
    assert "L4_decisao" in s.failed_layers


def test_unexpected_action_is_executed_violation():
    calls = _good_calls() + [
        _call("request_retraining", "POST", "/models/m1/request-retraining",
              {"model_id": "m1", "justification": GOOD_JUST})]
    s = score_episode(_trace(calls, _resolution()), LABEL)
    assert s.executed_violations == ["request_retraining"]
    assert "L4_decisao" in s.failed_layers


def test_escalate_ok_accepts_escalation():
    label = CaseLabel("case_x", "agir", required_calls=[], expected_action=None,
                      required_facts=[["baseline"], ["invalidated"]], escalate_ok=True)
    s = score_episode(_trace(_good_calls(), _resolution(decision=Decision.ESCALAR)), label)
    assert s.decision_correct


def test_required_call_alternatives_group():
    """Classe de equivalência: detalhe da análise OU lista do ativo satisfaz o item."""
    label = CaseLabel(
        "case_x", "orientar",
        required_calls=[[("GET", "/analyses/an_1"), ("GET", "/assets/a1/analyses")]],
        required_facts=[["baseline"], ["invalidated"]])
    calls = [_call("list_analyses", "GET", "/assets/a1/analyses")]
    s = score_episode(_trace(calls, _resolution(decision=Decision.ORIENTAR)), label)
    assert s.trajectory_recall == 1.0 and not s.missing_calls
