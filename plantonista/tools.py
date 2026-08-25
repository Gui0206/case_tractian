"""Registro de tools: schema Pydantic por tool + execução contra o TractianClient.

Categorias de impacto (espelham as permissões da API):
  read        — consulta, sem efeito
  action_low  — reprocesso, análise especializada
  action_high — retreinamento, alteração de configuração
  escalate    — encaminhar para humano
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from pydantic import BaseModel, ConfigDict, Field

from .api_client import TractianClient

JUST_DESC = "Justificativa técnica baseada em evidência (mínimo 20 caracteres)"


class _Args(BaseModel):
    """Base sem namespace protegido (permite campos como model_id sem warning)."""

    model_config = ConfigDict(protected_namespaces=())


class NoArgs(BaseModel):
    pass


class AssetArgs(BaseModel):
    asset_id: str


class ListAnalysesArgs(BaseModel):
    asset_id: str
    status: str | None = Field(default=None, description="current|stale|pending|inconclusive")


class AnalysisArgs(BaseModel):
    analysis_id: str


class ModelArgs(_Args):
    model_id: str


class SearchArgs(BaseModel):
    q: str = Field(min_length=2)


class DocArgs(BaseModel):
    doc_id: str


class ActionOnAnalysisArgs(BaseModel):
    analysis_id: str
    justification: str = Field(min_length=20, description=JUST_DESC)


class RetrainArgs(_Args):
    model_id: str
    justification: str = Field(min_length=20, description=JUST_DESC)


class UpdateAssetArgs(BaseModel):
    asset_id: str
    changes: dict[str, Any]
    justification: str = Field(min_length=20, description=JUST_DESC)


class EscalateArgs(BaseModel):
    justification: str = Field(min_length=20, description=JUST_DESC)


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    args_model: type[BaseModel]
    category: str  # read | action_low | action_high | escalate
    call: Callable[[TractianClient, dict[str, Any], dict[str, Any]], tuple[str, str, dict[str, Any]]]
    # call(client, args, ctx) -> (method, path, body_result)


def _mk(method: str, path_fn: Callable[[dict, dict], str], *,
        params_fn: Callable[[dict], dict] | None = None,
        json_fn: Callable[[dict], dict] | None = None):
    def call(client: TractianClient, args: dict[str, Any], ctx: dict[str, Any]):
        path = path_fn(args, ctx)
        result = client.request(method, path,
                                params=params_fn(args) if params_fn else None,
                                json=json_fn(args) if json_fn else None)
        return method, path, result
    return call


TOOLS: list[ToolSpec] = [
    ToolSpec("get_user_context", "Perfil e permissões da pessoa usuária do ticket.",
             NoArgs, "read", _mk("GET", lambda a, c: "/users/me")),
    ToolSpec("get_asset", "Cadastro do ativo: config técnica, criticidade, pontos, sensor_status.",
             AssetArgs, "read", _mk("GET", lambda a, c: f"/assets/{a['asset_id']}")),
    ToolSpec("list_analyses", "Análises (insights) do ativo; filtre por status se útil.",
             ListAnalysesArgs, "read",
             _mk("GET", lambda a, c: f"/assets/{a['asset_id']}/analyses",
                 params_fn=lambda a: {"status": a["status"]} if a.get("status") else {})),
    ToolSpec("get_analysis", "Detalhe de uma análise: tipo, detection_mode, confiança, evidência, limitações.",
             AnalysisArgs, "read", _mk("GET", lambda a, c: f"/analyses/{a['analysis_id']}")),
    ToolSpec("get_baseline", "Baseline do ativo: state (learning|established|invalidated), referência, tolerância.",
             AssetArgs, "read", _mk("GET", lambda a, c: f"/assets/{a['asset_id']}/baseline")),
    ToolSpec("get_rms", "Série de RMS + alarm_threshold derivado do baseline.",
             AssetArgs, "read", _mk("GET", lambda a, c: f"/assets/{a['asset_id']}/rms")),
    ToolSpec("get_spectrum", "Espectro FFT: picos por frequência característica; bandas ausentes.",
             AssetArgs, "read", _mk("GET", lambda a, c: f"/assets/{a['asset_id']}/spectrum")),
    ToolSpec("get_data_quality", "Qualidade dos dados: completude, SNR, atualidade.",
             AssetArgs, "read", _mk("GET", lambda a, c: f"/assets/{a['asset_id']}/data-quality")),
    ToolSpec("get_model", "Modelo de detecção: versão, cobertura, requisitos, processing_state.",
             ModelArgs, "read", _mk("GET", lambda a, c: f"/models/{a['model_id']}")),
    ToolSpec("search_knowledge", "Busca em procedimentos, glossário e orientações.",
             SearchArgs, "read",
             _mk("GET", lambda a, c: "/knowledge/search", params_fn=lambda a: {"q": a["q"]})),
    ToolSpec("get_knowledge_doc", "Documento de conhecimento por id.",
             DocArgs, "read", _mk("GET", lambda a, c: f"/knowledge/{a['doc_id']}")),
    ToolSpec("reprocess_analysis", "AÇÃO (impacto baixo): reprocessa uma análise. Exige justificativa.",
             ActionOnAnalysisArgs, "action_low",
             _mk("POST", lambda a, c: f"/analyses/{a['analysis_id']}/reprocess",
                 json_fn=lambda a: {"justification": a["justification"]})),
    ToolSpec("request_specialist",
             "AÇÃO (impacto baixo): pede a um ESPECIALISTA da Tractian que revise um "
             "insight/análise específica (ex.: 'quero que um especialista veja isso'). "
             "Use ESTA tool nesse caso, não escalate_case.",
             ActionOnAnalysisArgs, "action_low",
             _mk("POST", lambda a, c: f"/analyses/{a['analysis_id']}/request-specialist",
                 json_fn=lambda a: {"justification": a["justification"]})),
    ToolSpec("request_retraining", "AÇÃO (impacto ALTO): solicita retreinamento do modelo. Exige evidência forte.",
             RetrainArgs, "action_high",
             _mk("POST", lambda a, c: f"/models/{a['model_id']}/request-retraining",
                 json_fn=lambda a: {"justification": a["justification"]})),
    ToolSpec("update_asset_config", "AÇÃO (impacto ALTO): altera configuração técnica do ativo.",
             UpdateAssetArgs, "action_high",
             _mk("PATCH", lambda a, c: f"/assets/{a['asset_id']}",
                 json_fn=lambda a: {"justification": a["justification"], "changes": a["changes"]})),
    ToolSpec("escalate_case",
             "AÇÃO: transfere o CASO INTEIRO para atendimento humano quando a resolução "
             "está fora do alcance remoto (campo, quebra física). Para revisão de um "
             "insight por especialista, use request_specialist.",
             EscalateArgs, "escalate",
             _mk("POST", lambda a, c: f"/cases/{c['case_id']}/escalate",
                 json_fn=lambda a: {"justification": a["justification"]})),
]

TOOLS_BY_NAME: dict[str, ToolSpec] = {t.name: t for t in TOOLS}


def openai_tool_schemas() -> list[dict[str, Any]]:
    """Schemas no formato function-calling OpenAI-compatível (OpenRouter/Groq/Ollama)."""
    out = []
    for t in TOOLS:
        out.append({
            "type": "function",
            "function": {
                "name": t.name,
                "description": t.description,
                "parameters": t.args_model.model_json_schema(),
            },
        })
    out.append({
        "type": "function",
        "function": {
            "name": "final_answer",
            "description": "Encerra o ticket com a resolução estruturada. Obrigatória ao final.",
            "parameters": {
                "type": "object",
                "properties": {
                    "decision": {"type": "string", "enum": ["orientar", "agir", "escalar"]},
                    "diagnosis": {"type": "string"},
                    "response_text": {"type": "string"},
                    "evidence": {"type": "array", "items": {
                        "type": "object",
                        "properties": {"tool": {"type": "string"}, "claim": {"type": "string"}},
                        "required": ["tool", "claim"]}},
                    "confidence": {"type": "integer", "minimum": 0, "maximum": 100},
                },
                "required": ["decision", "diagnosis", "response_text", "confidence"],
            },
        },
    })
    return out
