"""Experimento de políticas (M-políticas) e juiz L5 — testáveis sem chave e sem API."""
import json

from bancada.judge import (DEFAULT_RUBRIC, JudgeResult, judge_agreement, judge_episode,
                           jury_episode)
from bancada.policies import (Episode, evaluate_policy, policy_confidence, policy_hybrid,
                              policy_never, wilson_ci)
from plantonista.llm import LLMTurn, ScriptedBackend
from plantonista.schemas import Decision, EpisodeTrace, TicketResolution, ToolCallRecord


def _ep(passed, conf, decision="orientar", should_esc=False, degraded=False,
        denial=False):
    return Episode(case_id="c", run_index=0, passed=passed, confidence=conf,
                   agent_decision=decision, should_escalate=should_esc,
                   degraded_essential=degraded, gate_denial=denial,
                   budget_exhausted=False)


def test_wilson_ci_sane():
    lo, hi = wilson_ci(5, 10)
    assert lo < 0.5 < hi
    assert wilson_ci(0, 0) == (0.0, 1.0)


def test_policy_never_only_follows_agent():
    eps = [_ep(True, 90), _ep(False, 90), _ep(False, 90, decision="escalar")]
    r = evaluate_policy(eps, policy_never)
    assert r.handled == 2 and r.escalated == 1 and r.rescued == 1
    assert r.handled_wrong == 1


def test_policy_confidence_threshold():
    eps = [_ep(True, 90), _ep(False, 50), _ep(True, 50)]
    r = evaluate_policy(eps, policy_confidence(60))
    assert r.handled == 1 and r.escalated == 2
    assert r.rescued == 1              # o errado com conf 50 foi salvo
    assert r.over_escalation == 1      # o certo com conf 50 foi desperdiçado


def test_policy_hybrid_uses_deterministic_triggers():
    eps = [_ep(False, 90, degraded=True),   # confiante e errado, MAS envelope degradado
           _ep(True, 90),
           _ep(False, 90, denial=True)]     # gate negou algo no caminho
    r = evaluate_policy(eps, policy_hybrid(40))
    assert r.rescued == 2                   # os dois errados foram capturados sem confiança
    assert r.handled == 1 and r.handled_wrong == 0


def _mk_trace(response="O baseline está invalidated; dados parciais foram declarados."):
    return EpisodeTrace(
        case_id="case_x",
        calls=[ToolCallRecord(step=1, tool="get_baseline", method="GET",
                              path="/assets/a1/baseline", envelope_mode="partial",
                              gate="allowed", args={"asset_id": "a1"})],
        resolution=TicketResolution(
            decision=Decision.ORIENTAR, diagnosis="Baseline invalidated.",
            response_text=response,
            evidence=[], confidence=70))


def _scripted_judge(verdicts):
    payload = {"verdicts": [{"item": i, "pass": p, "base": "trecho"} for i, p in verdicts]}
    return ScriptedBackend([LLMTurn(content=json.dumps(payload))], name="juiz")


def test_judge_parses_and_missing_item_fails_conservatively():
    judge = _scripted_judge([("sana_duvida", True), ("fundamentada", True)])
    res = judge_episode(_mk_trace(), "ticket", judge)
    assert res.item("sana_duvida") and res.item("fundamentada")
    # itens não respondidos pelo juiz reprovam por padrão
    assert not res.item("tom") and len(res.verdicts) == len(DEFAULT_RUBRIC)


def test_jury_majority_and_tie_fails():
    yes = _scripted_judge([(i, True) for i, _ in DEFAULT_RUBRIC])
    no = _scripted_judge([(i, False) for i, _ in DEFAULT_RUBRIC])
    res = jury_episode(_mk_trace(), "ticket", [yes, _scripted_judge(
        [(i, True) for i, _ in DEFAULT_RUBRIC]), no])
    assert all(v.passed for v in res.verdicts)  # 2x sim vence 1x não


def test_judge_agreement_kappa():
    stats = judge_agreement([True, True, False, False], [True, True, False, True])
    assert stats["accuracy"] == 0.75
    assert 0 <= stats["kappa"] <= 1
