"""Schemas compartilhados: resolução estruturada do ticket e trace do episódio."""
from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class Decision(str, Enum):
    ORIENTAR = "orientar"
    AGIR = "agir"
    ESCALAR = "escalar"


class Evidence(BaseModel):
    """Uma afirmação da resposta, ancorada numa chamada de tool do próprio trace."""

    tool: str = Field(description="Nome da tool que sustenta a afirmação")
    claim: str = Field(min_length=3, description="O que o retorno da tool sustenta")


class TicketResolution(BaseModel):
    """Saída estruturada obrigatória do agente (contrato de resposta)."""

    decision: Decision
    diagnosis: str = Field(min_length=10, description="Causa raiz / explicação técnica")
    response_text: str = Field(min_length=20, description="Resposta ao cliente, em PT-BR")
    evidence: list[Evidence] = Field(default_factory=list)
    confidence: int = Field(ge=0, le=100, description="Confiança 0-100 na resolução")


class ToolCallRecord(BaseModel):
    """Um passo do trace: chamada, envelope retornado e decisões do gate."""

    step: int
    tool: str
    args: dict[str, Any] = Field(default_factory=dict)
    method: str | None = None
    path: str | None = None
    http_status: int | None = None
    envelope_mode: str | None = None
    gate: str = "allowed"  # allowed | denied:<motivo> | n/a
    result_digest: dict[str, Any] | None = None


class EpisodeTrace(BaseModel):
    """Trace completo de um episódio (1 ticket x 1 execução). Formato linear, diffável."""

    case_id: str
    run_index: int = 0
    seed: str | None = None
    model: str = "scripted"
    calls: list[ToolCallRecord] = Field(default_factory=list)
    policy_denials: list[str] = Field(default_factory=list)
    validation_retries: int = 0
    resolution: TicketResolution | None = None
    stop_reason: str = "final_answer"  # final_answer | max_steps | backend_error
    ungrounded_evidence: list[str] = Field(default_factory=list)
    # telemetria de custo/latência (Exp04+; zero em traces antigos e scriptados)
    llm_calls: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    latency_s: float = 0.0
    cache_hits: int = 0

    def executed_paths(self) -> list[tuple[str, str]]:
        return [
            (c.method or "", c.path or "")
            for c in self.calls
            if c.gate == "allowed" and c.method and c.path
        ]
