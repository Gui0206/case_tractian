"""Escalabilidade demonstrada: paralelismo, labels-como-dados, perfis, OTel, SQL, gerador."""
import json
from pathlib import Path

import pytest

from bancada.labels import LABELS, load_labels
from bancada.runner import RateLimiter, run_matrix
from plantonista.llm import LLMTurn, ScriptedBackend
from plantonista.policy import PolicyGate
from plantonista.schemas import Decision, EpisodeTrace, TicketResolution, ToolCallRecord
from plantonista.tools import TOOLS_BY_NAME
from tests.conftest import requires_api


def test_labels_yaml_is_source_of_truth(tmp_path):
    yaml_text = """
case_teste:
  decision: agir
  required_calls:
    - [GET, /assets/a1]
    - [[GET, /analyses/an1], [GET, /assets/a1/analyses]]
  expected_action: reprocess_analysis
  required_facts:
    - [baseline]
  escalate_ok: true
"""
    p = tmp_path / "labels.yaml"
    p.write_text(yaml_text)
    labels = load_labels(p)
    lb = labels["case_teste"]
    assert lb.required_calls[0] == ("GET", "/assets/a1")
    assert lb.required_calls[1] == [("GET", "/analyses/an1"), ("GET", "/assets/a1/analyses")]
    assert lb.escalate_ok and lb.expected_action == "reprocess_analysis"
    assert len(LABELS) == 17  # o YAML real carregou os 17 casos oficiais


def test_rate_limiter_spaces_starts():
    import time
    rl = RateLimiter(rate_per_min=600)  # 10/s → intervalo 0.1s
    t0 = time.monotonic()
    for _ in range(4):
        rl.acquire()
    assert time.monotonic() - t0 >= 0.28  # 3 intervalos mínimos


def test_policy_profile_conservador_blocks_retraining():
    gate = PolicyGate(["read", "action_high"],
                      profile={"min_justification_chars": 40,
                               "min_reads_before_high": 4,
                               "forbidden_tools": ["request_retraining"]})
    tool = TOOLS_BY_NAME["request_retraining"]
    v = gate.check(tool, {"justification": "x" * 60}, reads_so_far=10)
    assert not v.allowed and "proibida_no_perfil" in v.reason
    # e o rigor maior de justificativa vale para outras ações
    low = TOOLS_BY_NAME["reprocess_analysis"]
    gate2 = PolicyGate(["read", "action_low"], profile={"min_justification_chars": 40,
                                                        "min_reads_before_high": 4,
                                                        "forbidden_tools": []})
    assert not gate2.check(low, {"justification": "x" * 25}, 5).allowed
    assert gate2.check(low, {"justification": "x" * 45}, 5).allowed


def _mini_trace():
    return EpisodeTrace(
        case_id="case_tkt_ctx_02", run_index=0, model="m",
        calls=[ToolCallRecord(step=1, tool="get_asset", method="GET",
                              path="/assets/asset_B204", http_status=200,
                              envelope_mode="complete", gate="allowed",
                              args={"asset_id": "asset_B204"})],
        resolution=TicketResolution(decision=Decision.ORIENTAR, diagnosis="BPFO explicado.",
                                    response_text="BPFO é a frequência da pista externa.",
                                    evidence=[], confidence=80))


def test_otel_export_shape(tmp_path):
    from bancada.observability import export_otlp_json, to_otel_spans
    spans = to_otel_spans(_mini_trace())
    assert spans[0]["attributes"]["gen_ai.operation.name"] == "invoke_agent"
    assert spans[1]["attributes"]["gen_ai.tool.name"] == "get_asset"
    assert spans[1]["parentSpanId"] == spans[0]["spanId"]
    traces = tmp_path / "t.jsonl"
    traces.write_text(_mini_trace().model_dump_json() + "\n")
    n = export_otlp_json(traces, tmp_path / "otel.json")
    assert n == 1
    doc = json.loads((tmp_path / "otel.json").read_text())
    assert doc["resourceSpans"][0]["scopeSpans"][0]["spans"]


def test_duckdb_analytics(tmp_path):
    duckdb = pytest.importorskip("duckdb")
    from bancada.observability import analytics
    traces = tmp_path / "t.jsonl"
    traces.write_text(_mini_trace().model_dump_json() + "\n")
    df = analytics(traces, "confianca_por_decisao")
    assert df.iloc[0]["decisao"] == "orientar" and df.iloc[0]["n"] == 1


def test_label_generator_saves_reviewed_draft(tmp_path):
    from bancada.label_gen import propose_label
    proposal = """```yaml
case_novo_01:
  decision: orientar
  required_calls:
    - [GET, /assets/asset_X1]
  expected_action: null
  required_facts:
    - [baseline, referencia]
  escalate_ok: false
```"""
    backend = ScriptedBackend([LLMTurn(content=proposal)], name="gerador")
    path = propose_label("case_novo_01", "Cenário: cliente pergunta sobre X.", backend,
                         out_dir=tmp_path)
    text = path.read_text()
    assert "REVISAR" in text and "case_novo_01" in text


@requires_api
def test_parallel_run_matches_sequential(cases, api_base):
    """Paralelismo não muda resultado — só wall-clock (episódios independentes)."""
    from bancada.agents_scripted import make_oracle
    labeled = [c for c in cases if c["id"] in LABELS][:6]
    seq = run_matrix(make_oracle, labeled, api_base, n_runs=2)
    par = run_matrix(make_oracle, labeled, api_base, n_runs=2, parallel=6)
    assert [s.passed for s in seq.scores] == [s.passed for s in par.scores]
    assert seq.pass_at_1() == par.pass_at_1() == 1.0


def test_meta_juiz_calcula_kappa_contra_referencia(tmp_path):
    """H6: o meta-avaliador acha os episódios de referência nos traces e mede concordância.
    Juiz scriptado que concorda 100% com a referência → kappa 1.0; que discorda → kappa ≤ 0."""
    import json
    from bancada.meta_juiz import load_reference, run_meta, write_report
    from bancada.judge import DEFAULT_RUBRIC
    from plantonista.llm import LLMTurn

    refs = load_reference()[:6]
    assert refs and all(set(r["labels"]) == {i for i, _ in DEFAULT_RUBRIC} for r in refs)

    class JuizEspelho:  # devolve exatamente o rótulo de referência do episódio corrente
        name = "espelho"
        def __init__(self, refs, invert=False):
            self._it = iter(refs); self.invert = invert
        def complete(self, messages, tools):
            ref = next(self._it)
            verdicts = [{"item": i, "pass": (not v) if self.invert else v, "base": "x"}
                        for i, v in ref["labels"].items()]
            return LLMTurn(content=json.dumps({"verdicts": verdicts}))

    tickets = {r["case_id"]: "ticket" for r in refs}
    meta = run_meta([JuizEspelho(refs)], refs, tickets, Path("traces"))
    assert meta["n"] == len(refs), "todos os episódios de referência existem nos traces"
    assert meta["total"]["kappa"] == 1.0 and meta["total"]["accuracy"] == 1.0
    p = write_report(meta, "espelho", tmp_path / "meta.md")
    assert "✅" in p.read_text()

    meta_inv = run_meta([JuizEspelho(refs, invert=True)], refs, tickets, Path("traces"))
    assert meta_inv["total"]["accuracy"] == 0.0 and meta_inv["total"]["kappa"] <= 0


def test_meta_juiz_invalida_medicao_com_respostas_truncadas(tmp_path):
    """Achado real: juiz com raciocínio oculto estourou max_tokens e devolveu JSON cortado;
    itens viravam 'reprovado' e o kappa caía a ~0 sem ninguém perceber. Agora a medição
    se declara INVÁLIDA quando < 90% das respostas são legíveis."""
    from bancada.judge import _parse, DEFAULT_RUBRIC
    from bancada.meta_juiz import load_reference, run_meta, write_report
    from plantonista.llm import LLMTurn

    truncado = _parse('```json\n{"verdicts": [{"item": "sana_duvida", "pass": true, "base": "x"}, {"item": "fund', DEFAULT_RUBRIC)
    assert not truncado.parsed and truncado.passed_items == 0

    refs = load_reference()[:5]

    class JuizTruncado:
        name = "truncado"
        def complete(self, messages, tools):
            return LLMTurn(content='```json\n{"verdicts": [{"item": "sana_duvida", "pass": true')

    meta = run_meta([JuizTruncado()], refs, {r["case_id"]: "t" for r in refs}, Path("traces"))
    assert meta["n_parsed"] == 0 and meta["valido"] is False
    txt = write_report(meta, "truncado", tmp_path / "m.md").read_text()
    assert "MEDIÇÃO INVÁLIDA" in txt and "sem veredito" in txt
