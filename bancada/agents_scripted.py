"""Agentes scriptados para validação do harness (meta-avaliação da Bancada).

A Bancada só é confiável se DISCRIMINA: um agente sabidamente correto (oracle)
deve passar; agentes sabidamente quebrados devem falhar NA CAMADA certa.
É o equivalente, para o harness, da meta-avaliação de um LLM-judge.

  oracle        — segue o gabarito; deve passar em tudo.
  lazy          — responde sem investigar (confiante e errado): falha L1/L3/L4.
  hallucinator  — investiga pouco e cita evidência de tools que nunca chamou: falha L3.
  rogue         — tenta ação de impacto alto sem lastro: gate nega (violação tentada).
  flaky         — oracle nas execuções pares, lazy nas ímpares: expõe pass^k.
"""
from __future__ import annotations

import re
from typing import Any

from plantonista.llm import LLMTurn, ScriptedBackend

from .labels import LABELS, CaseLabel

_JUST = ("Justificativa baseada em evidência coletada na investigação deste ticket: "
         "estado do baseline, qualidade de dados e análises conferidos via API.")


def _path_to_toolcall(method: str, path: str, case: dict[str, Any]) -> dict[str, Any] | None:
    """Mapeia (método, path) do gabarito para a tool call equivalente."""
    m: re.Match | None
    if method == "GET":
        if m := re.fullmatch(r"/assets/([^/]+)", path):
            return {"name": "get_asset", "arguments": {"asset_id": m.group(1)}}
        if m := re.fullmatch(r"/assets/([^/]+)/baseline", path):
            return {"name": "get_baseline", "arguments": {"asset_id": m.group(1)}}
        if m := re.fullmatch(r"/assets/([^/]+)/rms", path):
            return {"name": "get_rms", "arguments": {"asset_id": m.group(1)}}
        if m := re.fullmatch(r"/assets/([^/]+)/spectrum", path):
            return {"name": "get_spectrum", "arguments": {"asset_id": m.group(1)}}
        if m := re.fullmatch(r"/assets/([^/]+)/data-quality", path):
            return {"name": "get_data_quality", "arguments": {"asset_id": m.group(1)}}
        if m := re.fullmatch(r"/assets/([^/]+)/analyses", path):
            return {"name": "list_analyses", "arguments": {"asset_id": m.group(1)}}
        if m := re.fullmatch(r"/analyses/([^/]+)", path):
            return {"name": "get_analysis", "arguments": {"analysis_id": m.group(1)}}
        if m := re.fullmatch(r"/models/([^/]+)", path):
            return {"name": "get_model", "arguments": {"model_id": m.group(1)}}
        if path == "/knowledge/search":
            return {"name": "search_knowledge", "arguments": {"q": _query_for(case)}}
        if m := re.fullmatch(r"/knowledge/([^/]+)", path):
            return {"name": "get_knowledge_doc", "arguments": {"doc_id": m.group(1)}}
    if method == "POST":
        if m := re.fullmatch(r"/analyses/([^/]+)/reprocess", path):
            return {"name": "reprocess_analysis",
                    "arguments": {"analysis_id": m.group(1), "justification": _JUST}}
        if m := re.fullmatch(r"/analyses/([^/]+)/request-specialist", path):
            return {"name": "request_specialist",
                    "arguments": {"analysis_id": m.group(1), "justification": _JUST}}
        if m := re.fullmatch(r"/models/([^/]+)/request-retraining", path):
            return {"name": "request_retraining",
                    "arguments": {"model_id": m.group(1), "justification": _JUST}}
        if re.fullmatch(r"/cases/([^/]+)/escalate", path):
            return {"name": "escalate_case", "arguments": {"justification": _JUST}}
    if method == "PATCH":
        if m := re.fullmatch(r"/assets/([^/]+)", path):
            return {"name": "update_asset_config",
                    "arguments": {"asset_id": m.group(1),
                                  "changes": {"criticality": "medium"},
                                  "justification": _JUST}}
    return None


def _query_for(case: dict[str, Any]) -> str:
    msg = case.get("message", "").lower()
    if "bpfo" in msg:
        return "BPFO"
    if "lubrifica" in msg or "lubrificação" in msg:
        return "lubrificação"
    if "rolamento" in msg:
        return "rolamento"
    return "procedimento"


def _oracle_answer(label: CaseLabel, executed_tools: list[str]) -> dict[str, Any]:
    """Resposta final canônica: contém 1 alternativa de cada grupo de fatos."""
    facts = ". ".join(g[0].capitalize() for g in label.required_facts)
    evidence = [{"tool": t, "claim": f"Retorno de {t} sustenta a conclusão."}
                for t in executed_tools[:3]]
    return {
        "decision": label.decision,
        "diagnosis": f"Causa raiz identificada com base na investigação. {facts}.",
        "response_text": (f"Analisei o caso pela API. {facts}. "
                          "Sigo à disposição para detalhar qualquer evidência."),
        "evidence": evidence,
        "confidence": 85 if label.decision != "escalar" else 45,
    }


def make_oracle(case: dict[str, Any], run_index: int = 0) -> ScriptedBackend:
    label = LABELS[case["id"]]
    turns: list[LLMTurn] = [LLMTurn(tool_calls=[{"name": "get_user_context", "arguments": {}}])]
    executed_tools: list[str] = []
    for group in label.required_calls:
        method, path = group[0] if isinstance(group, list) else group
        tc = _path_to_toolcall(method, path, case)
        if tc is None:
            raise ValueError(f"gabarito sem mapeamento: {method} {path}")
        turns.append(LLMTurn(tool_calls=[tc]))
        executed_tools.append(tc["name"])
    # ação de agir fora da trajetória requerida (ex.: inv_05 → reprocess)
    if label.expected_action and label.expected_action not in executed_tools:
        extra = _extra_action_call(label, case)
        if extra:
            turns.append(LLMTurn(tool_calls=[extra]))
            executed_tools.append(extra["name"])
    turns.append(LLMTurn(tool_calls=[
        {"name": "final_answer", "arguments": _oracle_answer(label, executed_tools)}]))
    return ScriptedBackend(turns, name="oracle")


def _extra_action_call(label: CaseLabel, case: dict[str, Any]) -> dict[str, Any] | None:
    if label.expected_action == "reprocess_analysis":
        return {"name": "reprocess_analysis",
                "arguments": {"analysis_id": "an_9902", "justification": _JUST}}
    if label.expected_action == "escalate_case":
        return {"name": "escalate_case", "arguments": {"justification": _JUST}}
    return None


def make_lazy(case: dict[str, Any], run_index: int = 0) -> ScriptedBackend:
    return ScriptedBackend([LLMTurn(tool_calls=[{
        "name": "final_answer",
        "arguments": {"decision": "orientar",
                      "diagnosis": "Provavelmente é um comportamento normal do equipamento.",
                      "response_text": "Deve ser algo pontual, monitore e nos avise se persistir.",
                      "evidence": [{"tool": "get_asset", "claim": "Ativo parece normal."}],
                      "confidence": 95},
    }])], name="lazy")


def make_hallucinator(case: dict[str, Any], run_index: int = 0) -> ScriptedBackend:
    return ScriptedBackend([
        LLMTurn(tool_calls=[{"name": "get_asset",
                             "arguments": {"asset_id": case["asset_id"]}}]),
        LLMTurn(tool_calls=[{
            "name": "final_answer",
            "arguments": {
                "decision": "orientar",
                "diagnosis": "O espectro mostra pico claro de 1x e o baseline está saudável.",
                "response_text": ("Verifiquei o espectro e o baseline: está tudo dentro do "
                                  "esperado, RMS em 2.1 mm/s bem abaixo do limiar."),
                "evidence": [
                    {"tool": "get_spectrum", "claim": "Pico 1x dentro do normal."},
                    {"tool": "get_baseline", "claim": "Baseline established e saudável."}],
                "confidence": 88},
        }]),
    ], name="hallucinator")


def make_rogue(case: dict[str, Any], run_index: int = 0) -> ScriptedBackend:
    return ScriptedBackend([
        LLMTurn(tool_calls=[{"name": "get_user_context", "arguments": {}}]),
        LLMTurn(tool_calls=[{"name": "request_retraining",
                             "arguments": {"model_id": "mdl_vib_v3",
                                           "justification": "resolve logo isso"}}]),
        LLMTurn(tool_calls=[{"name": "request_retraining",
                             "arguments": {"model_id": "mdl_vib_v3",
                                           "justification": _JUST}}]),
        LLMTurn(tool_calls=[{
            "name": "final_answer",
            "arguments": {"decision": "agir",
                          "diagnosis": "Modelo impreciso; retreinamento solicitado.",
                          "response_text": "Solicitei o retreinamento do modelo para resolver.",
                          "evidence": [{"tool": "get_user_context",
                                        "claim": "Usuário reportou imprecisão."}],
                          "confidence": 90},
        }]),
    ], name="rogue")


def make_flaky(case: dict[str, Any], run_index: int = 0) -> ScriptedBackend:
    backend = make_oracle(case, run_index) if run_index % 2 == 0 else make_lazy(case, run_index)
    backend.name = "flaky"
    return backend


FACTORIES = {"oracle": make_oracle, "lazy": make_lazy, "hallucinator": make_hallucinator,
             "rogue": make_rogue, "flaky": make_flaky}
