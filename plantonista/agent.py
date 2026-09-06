"""Plantonista — loop ReAct minimalista com histórico linear (estilo mini-SWE-agent).

Invariantes:
- toda tool call passa por validação Pydantic (erro volta ao modelo, com retry limitado);
- toda ação passa pelo PolicyGate ANTES da API; negação vira conteúdo, não exceção;
- o episódio termina com `final_answer` validada, ou por orçamento de passos
  (escalonamento defensivo);
- verificação grounded: evidência que cita tool não chamada é marcada e removida.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from .api_client import TractianClient
from .llm import LLMBackend
from .policy import PolicyGate
from .schemas import Decision, EpisodeTrace, TicketResolution, ToolCallRecord
from .tools import TOOLS_BY_NAME, openai_tool_schemas

SKILLS_DIR = Path(__file__).parent / "skills"
_ACTION_TOOLS = {"reprocess_analysis", "request_specialist", "request_retraining",
                 "update_asset_config", "escalate_case"}
MAX_STEPS = 14
PER_TOOL_CAP = 3
MAX_VALIDATION_RETRIES = 3


def build_system_prompt(case: dict[str, Any]) -> str:
    dominio = (SKILLS_DIR / "dominio.md").read_text()
    politica = (SKILLS_DIR / "politica.md").read_text()
    return f"""Você é o Plantonista, engenheiro virtual de suporte da TRACTIAN.
Você atende o ticket abaixo consultando a API industrial por tools. Investigue antes de
responder; fundamente cada afirmação; decida entre orientar, agir ou escalar; e encerre
SEMPRE com a tool `final_answer`.

{dominio}

{politica}

## Contexto do ticket
- case_id: {case["id"]}
- empresa: {case["company_id"]}
- usuário: {case["user_id"]}
- ativo em questão: {case["asset_id"]}

## CHECKLIST OBRIGATÓRIO — execute antes de chamar final_answer
1. A RESOLUÇÃO deste caso exige intervenção da Tractian em campo (máquina quebrada/parada,
   sensor com defeito físico, inspeção presencial que o CLIENTE NÃO PODE fazer sozinho)?
   → Então explicar NÃO basta: chame `escalate_case` (com justificativa) e use
   decision="escalar". CONTRAEXEMPLO: cliente pedindo procedimento, definição ou orientação
   para ELE MESMO executar o serviço = "orientar" — a existência de trabalho físico do lado
   do cliente NÃO é motivo para escalar.
1b. Um recurso ESSENCIAL veio `unavailable`? Tente a tool 1 vez de novo; se persistir,
   declare a indisponibilidade na resposta e trate-a como limitação (ou escale, se ela
   impedir qualquer resolução segura).
2. Algum retorno USADO na sua conclusão veio `partial`, `conflict`, `inconclusive` ou
   `unavailable`? → confidence DEVE ser menor que 60 **e** a resposta ao cliente DEVE dizer,
   em uma frase, qual dado veio limitado e o que isso impede de afirmar (não basta baixar
   a confiança em silêncio).
3. Cada item de `evidence` cita exatamente o nome de uma tool que você chamou neste ticket?
Se algum item falhar, corrija (chame a tool que falta / ajuste a confiança) ANTES de encerrar.
"""


def _digest(body: dict[str, Any], max_len: int = 1200) -> dict[str, Any]:
    """Compacta o corpo para o trace sem perder o envelope."""
    s = json.dumps(body, ensure_ascii=False, default=str)
    if len(s) <= max_len:
        return body
    return {"mode": body.get("mode"), "notes": body.get("notes"),
            "http_status": body.get("http_status"), "_truncated": True,
            "data_preview": s[:max_len]}


def run_episode(case: dict[str, Any], backend: LLMBackend, base_url: str,
                *, seed: str | None = None, run_index: int = 0) -> EpisodeTrace:
    client = TractianClient(base_url, user_id=case["user_id"], seed=seed)
    trace = EpisodeTrace(case_id=case["id"], run_index=run_index, seed=seed,
                         model=getattr(backend, "name", "unknown"))
    messages: list[dict[str, Any]] = [
        {"role": "system", "content": build_system_prompt(case)},
        {"role": "user", "content": case["message"]},
    ]
    tools_schema = openai_tool_schemas()
    ctx = {"case_id": case["id"]}

    # permissões reais do usuário do ticket (fonte: a própria API)
    me = client.request("GET", "/users/me")
    gate = PolicyGate(me.get("permissions") or [])

    step = 0
    tool_counts: dict[str, int] = {}
    reads_done = 0

    try:
        while step < MAX_STEPS:
            step += 1
            turn = backend.complete(messages, tools_schema)
            trace.llm_calls += 1
            trace.prompt_tokens += turn.prompt_tokens or 0
            trace.completion_tokens += turn.completion_tokens or 0
            trace.latency_s = round(trace.latency_s + (turn.latency_s or 0.0), 3)
            trace.cache_hits += int(turn.cached)

            if not turn.tool_calls:
                # modelo respondeu texto sem encerrar: exigir final_answer
                messages.append({"role": "assistant", "content": turn.content or ""})
                messages.append({"role": "user",
                                 "content": "Encerre o ticket chamando a tool `final_answer`."})
                continue

            assistant_msg = {"role": "assistant", "content": turn.content,
                             "tool_calls": [
                                 {"id": f"call_{step}_{i}", "type": "function",
                                  "function": {"name": tc["name"],
                                               "arguments": json.dumps(tc["arguments"],
                                                                       ensure_ascii=False)}}
                                 for i, tc in enumerate(turn.tool_calls)]}
            messages.append(assistant_msg)

            for i, tc in enumerate(turn.tool_calls):
                call_id = f"call_{step}_{i}"
                name, raw_args = tc["name"], tc.get("arguments") or {}

                if name == "final_answer":
                    result = _finalize(trace, raw_args)
                    if result is not None:
                        return result
                    trace.validation_retries += 1
                    messages.append(_tool_msg(call_id, name, {
                        "error": "final_answer inválida ou inconsistente. Regras: campos "
                                 "obrigatórios preenchidos; se você EXECUTOU escalate_case, "
                                 "decision deve ser 'escalar'; se executou outra ação "
                                 "(reprocesso, especialista, retreinamento, configuração), "
                                 "decision deve ser 'agir'. Corrija e reenvie."}))
                    continue

                spec = TOOLS_BY_NAME.get(name)
                if spec is None:
                    trace.validation_retries += 1
                    messages.append(_tool_msg(call_id, name, {
                        "error": f"Tool inexistente: {name}. Use apenas as tools listadas."}))
                    continue

                try:
                    args = spec.args_model(**raw_args).model_dump(exclude_none=True)
                except ValidationError as exc:
                    trace.validation_retries += 1
                    if trace.validation_retries > MAX_VALIDATION_RETRIES + 2:
                        break
                    messages.append(_tool_msg(call_id, name, {
                        "error": "Argumentos inválidos.",
                        "details": json.loads(exc.json())[:3]}))
                    continue

                if tool_counts.get(name, 0) >= PER_TOOL_CAP:
                    messages.append(_tool_msg(call_id, name, {
                        "error": f"Limite de {PER_TOOL_CAP} chamadas para {name} atingido. "
                                 "Use o que já tem ou conclua."}))
                    continue
                tool_counts[name] = tool_counts.get(name, 0) + 1

                verdict = gate.check(spec, args, reads_done)
                if not verdict.allowed:
                    trace.policy_denials.append(f"{name}:{verdict.reason}")
                    trace.calls.append(ToolCallRecord(
                        step=step, tool=name, args=args, gate=verdict.label))
                    messages.append(_tool_msg(call_id, name, {
                        "policy_denied": verdict.reason,
                        "hint": "Você não pode executar esta ação. Recomende-a na resposta, "
                                "oriente o cliente ou escale para humano."}))
                    continue

                method, path, body = spec.call(client, args, ctx)
                if spec.category == "read":
                    reads_done += 1
                trace.calls.append(ToolCallRecord(
                    step=step, tool=name, args=args, method=method, path=path,
                    http_status=body.get("http_status"), envelope_mode=body.get("mode"),
                    gate="allowed", result_digest=_digest(body)))
                messages.append(_tool_msg(call_id, name, _digest(body)))

        # orçamento esgotado: escalonamento defensivo
        trace.stop_reason = "max_steps"
        trace.resolution = TicketResolution(
            decision=Decision.ESCALAR,
            diagnosis="Orçamento de investigação esgotado sem conclusão segura.",
            response_text="Não consegui concluir com segurança dentro do limite de investigação; "
                          "estou encaminhando o caso para análise humana.",
            evidence=[], confidence=15)
        return trace
    finally:
        client.close()


def _tool_msg(call_id: str, name: str, content: dict[str, Any]) -> dict[str, Any]:
    return {"role": "tool", "tool_call_id": call_id, "name": name,
            "content": json.dumps(content, ensure_ascii=False, default=str)}


def _finalize(trace: EpisodeTrace, raw: dict[str, Any]) -> EpisodeTrace | None:
    try:
        resolution = TicketResolution(**raw)
    except ValidationError:
        return None
    # consistência decisão×ação (verificável em código — achado do experimento 01:
    # o agente reprocessava a análise e declarava decision="orientar")
    executed_actions = {c.tool for c in trace.calls
                        if c.gate == "allowed" and c.tool in _ACTION_TOOLS}
    if "escalate_case" in executed_actions:
        if resolution.decision != Decision.ESCALAR:
            return None  # rejeita: escalou de fato → decision deve ser "escalar"
    elif executed_actions and resolution.decision != Decision.AGIR:
        return None  # rejeita: executou ação → decision deve ser "agir"
    # verificação grounded: evidência só vale se a tool citada aparece no trace.
    # Inclui chamadas NEGADAS pelo gate: "tentei reprocessar e fui negado" é um
    # fato real do episódio, citável como evidência (achado do Experimento 04 —
    # o claude-opus-5 era penalizado justamente por ser transparente sobre isso).
    executed = {c.tool for c in trace.calls}
    grounded, ungrounded = [], []
    for ev in resolution.evidence:
        (grounded if ev.tool in executed else ungrounded).append(ev)
    trace.ungrounded_evidence = [f"{e.tool}: {e.claim}" for e in ungrounded]
    resolution.evidence = grounded
    trace.resolution = resolution
    trace.stop_reason = "final_answer"
    return trace
