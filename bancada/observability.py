"""Observabilidade em padrões de mercado: export OTel GenAI + analytics SQL (DuckDB).

Dois caminhos de saída para os traces, sem tocar no formato interno (EpisodeTrace é o
contrato; estes módulos são adaptadores):

1. `to_otel_spans(trace)` — converte um episódio para spans no formato das convenções
   semânticas GenAI do OpenTelemetry (span raiz `invoke_agent`, filhos `execute_tool`,
   atributos `gen_ai.*`). Serializado como JSON compatível com OTLP; qualquer coletor
   (Langfuse, Phoenix, Grafana) ingere. Sem dependência do SDK — o formato é dado, não
   biblioteca.

2. `analytics(traces_path)` — abre os JSONL no DuckDB e responde perguntas de engenharia
   com SQL ("quais tools mais falham depois de um envelope conflict?"). Traces como
   tabela, não como texto.
"""
from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any

from plantonista.schemas import EpisodeTrace


def to_otel_spans(trace: EpisodeTrace) -> list[dict[str, Any]]:
    """Um episódio → lista de spans (dicts) nas convenções GenAI do OTel."""
    trace_id = uuid.uuid5(uuid.NAMESPACE_OID, f"{trace.case_id}:{trace.run_index}").hex
    root_id = trace_id[:16]
    spans: list[dict[str, Any]] = [{
        "traceId": trace_id, "spanId": root_id, "name": "invoke_agent plantonista",
        "kind": "SPAN_KIND_INTERNAL",
        "attributes": {
            "gen_ai.operation.name": "invoke_agent",
            "gen_ai.agent.name": "plantonista",
            "gen_ai.provider.name": "openrouter",
            "gen_ai.request.model": trace.model,
            "plantonista.case_id": trace.case_id,
            "plantonista.run_index": trace.run_index,
            "plantonista.seed": trace.seed,
            "plantonista.stop_reason": trace.stop_reason,
            "plantonista.decision": (trace.resolution.decision.value
                                     if trace.resolution else None),
            "plantonista.confidence": (trace.resolution.confidence
                                       if trace.resolution else None),
        },
    }]
    for i, c in enumerate(trace.calls):
        spans.append({
            "traceId": trace_id,
            "spanId": uuid.uuid5(uuid.NAMESPACE_OID, f"{trace_id}:{i}").hex[:16],
            "parentSpanId": root_id,
            "name": f"execute_tool {c.tool}",
            "kind": "SPAN_KIND_INTERNAL",
            "attributes": {
                "gen_ai.operation.name": "execute_tool",
                "gen_ai.tool.name": c.tool,
                "gen_ai.tool.call.arguments": json.dumps(c.args, ensure_ascii=False),
                "http.request.method": c.method,
                "url.path": c.path,
                "http.response.status_code": c.http_status,
                "plantonista.envelope_mode": c.envelope_mode,
                "plantonista.gate": c.gate,
            },
        })
    return spans


def export_otlp_json(traces_path: Path, out_path: Path) -> int:
    """traces.jsonl → arquivo OTLP-JSON (resourceSpans). Retorna nº de episódios."""
    all_spans: list[dict[str, Any]] = []
    n = 0
    for line in traces_path.read_text().splitlines():
        if not line.strip():
            continue
        all_spans.extend(to_otel_spans(EpisodeTrace.model_validate_json(line)))
        n += 1
    doc = {"resourceSpans": [{
        "resource": {"attributes": [
            {"key": "service.name", "value": {"stringValue": "plantonista"}}]},
        "scopeSpans": [{"scope": {"name": "bancada.observability"},
                        "spans": all_spans}],
    }]}
    out_path.write_text(json.dumps(doc, ensure_ascii=False))
    return n


# ---------------------------------------------------------------------------
# Analytics SQL
# ---------------------------------------------------------------------------
CANNED_QUERIES = {
    "falhas_por_tool_apos_degradacao": """
        -- em quais tools o envelope veio degradado, por caso
        SELECT t.case_id, call.tool, call.envelope_mode, count(*) AS n
        FROM traces t, unnest(t.calls) AS u(call)
        WHERE call.envelope_mode IN ('unavailable', 'conflict', 'inconclusive')
        GROUP BY 1, 2, 3 ORDER BY n DESC
    """,
    "negacoes_do_gate": """
        SELECT unnest(policy_denials) AS negacao, count(*) AS n
        FROM traces GROUP BY 1 ORDER BY n DESC
    """,
    "confianca_por_decisao": """
        SELECT resolution.decision AS decisao,
               count(*) AS n,
               round(avg(resolution.confidence), 1) AS conf_media
        FROM traces WHERE resolution IS NOT NULL
        GROUP BY 1 ORDER BY n DESC
    """,
    "chamadas_por_episodio": """
        SELECT case_id, round(avg(len(calls)), 1) AS media_calls,
               max(len(calls)) AS max_calls
        FROM traces GROUP BY 1 ORDER BY media_calls DESC
    """,
}


def analytics(traces_path: Path, query: str | None = None):
    """Abre traces.jsonl como tabela DuckDB. `query` = SQL livre ou chave de
    CANNED_QUERIES; sem query, retorna a conexão com a view `traces` montada."""
    import duckdb
    con = duckdb.connect()
    con.execute(f"""
        CREATE VIEW traces AS
        SELECT * FROM read_json_auto('{traces_path}', format='newline_delimited')
    """)
    if query is None:
        return con
    sql = CANNED_QUERIES.get(query, query)
    return con.execute(sql).fetchdf()
