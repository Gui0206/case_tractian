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


def test_evidencia_de_tentativa_negada_e_grounded():
    """Exp04: citar uma tool que o gate NEGOU é evidência válida — o evento existe
    no trace. Antes, transparência sobre a negação era punida como fabricação."""
    from plantonista.agent import _finalize
    from plantonista.schemas import EpisodeTrace, ToolCallRecord
    trace = EpisodeTrace(case_id="case_tkt_inv_08", run_index=0, model="m", calls=[
        ToolCallRecord(step=1, tool="get_asset", method="GET", path="/assets/a",
                       http_status=200, gate="allowed"),
        ToolCallRecord(step=2, tool="reprocess_analysis",
                       gate="denied:sem_permissao_action_low"),
    ])
    raw = {"decision": "orientar", "diagnosis": "Conflito de análises documentado.",
           "response_text": "Tentei reprocessar mas não tenho permissão; recomendo que um engenheiro execute.",
           "evidence": [{"tool": "get_asset", "claim": "config do ativo"},
                        {"tool": "reprocess_analysis", "claim": "reprocesso negado pelo gate"},
                        {"tool": "get_rms", "claim": "nunca chamei esta"}],
           "confidence": 45}
    out = _finalize(trace, raw)
    assert out is not None
    citadas = {e.tool for e in out.resolution.evidence}
    assert "reprocess_analysis" in citadas          # negada, mas real → grounded
    assert "get_rms" not in citadas                 # nunca aconteceu → removida
    assert len(out.ungrounded_evidence) == 1


def test_fato_obrigatorio_tolera_flexao_mas_nao_sinonimo():
    """Exp05: 'falsos positivos' reprovava por plural. Prefixo de palavra resolve flexão;
    sinônimo continua sendo responsabilidade do gabarito."""
    from bancada.layers import _fact_matches, _norm
    text = _norm("Sujeito a falsos positivos por referências antigas; faixa de 120 Hz ausente.")
    assert _fact_matches("falso positivo", text)
    assert _fact_matches("referencia antiga", text)
    assert _fact_matches("indisponi", _norm("dado indisponível"))   # prefixo, como antes
    assert not _fact_matches("banda", text)                          # 'faixa' não é 'banda'
    assert not _fact_matches("falso negativo", text)
