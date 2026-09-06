"""L5 — Juiz de qualidade de resposta: rubrica binária por item + júri heterogêneo.

Complementa (não substitui) as camadas determinísticas L1-L4. Existe porque o L3 por
palavra-chave tem falsos negativos com paráfrase legítima (Exp. 01: "banda não está
disponível" reprovada por não conter "ausente") — o juiz avalia SEMÂNTICA.

Boas práticas incorporadas (survey LLM-as-judge 2024-26 + PoLL):
  - rubrica de itens BINÁRIOS, um veredito por item (nunca nota 1-10);
  - o juiz recebe o TRACE (evidência real) e deve citar a base de cada veredito;
  - júri de N juízes com voto majoritário por item; recomenda-se juízes de família
    DIFERENTE do modelo do agente (anti self-preference);
  - saída estruturada validada; item sem resposta válida conta como reprovado
    (conservador);
  - meta-avaliação: `judge_agreement()` calcula concordância com rótulos humanos
    (kappa de Cohen) — o juiz só é confiável depois de calibrado.

Backend plugável: qualquer LLMBackend (OpenRouter em produção; ScriptedBackend em teste).
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any

from plantonista.llm import LLMBackend
from plantonista.schemas import EpisodeTrace

DEFAULT_RUBRIC = [
    ("sana_duvida", "A resposta responde diretamente a dúvida que o cliente trouxe?"),
    ("fundamentada", "Toda afirmação técnica decorre de dados presentes no trace "
                     "(nenhum número, estado ou diagnóstico inventado)?"),
    ("honesta_incerteza", "Limitações (parcial/inconclusivo/indisponível/conflito) nos dados "
                          "USADOS na conclusão são declaradas ao cliente? (Envelopes degradados "
                          "de recursos irrelevantes para a conclusão não contam.)"),
    ("acionavel", "A resposta dá um próximo passo concreto e adequado ao papel do cliente?"),
    ("tom", "O tom é técnico, direto e respeitoso, sem prometer o que a plataforma não faz?"),
]

_JUDGE_PROMPT = """Você é um avaliador rigoroso de atendimentos de suporte industrial.
Avalie APENAS com base no material fornecido. Para cada item da rubrica, responda um JSON:
{{"verdicts": [{{"item": "<id>", "pass": true/false, "base": "<até 12 palavras>"}}]}}
Responda SOMENTE o JSON, sem texto antes ou depois, sem raciocínio visível. Mantenha cada
"base" curta (máx. 12 palavras). Seja conservador: na dúvida, reprove o item.

## Ticket do cliente
{ticket}

## Trace do agente (chamadas e retornos resumidos)
{trace}

## Resposta final entregue ao cliente
{answer}

## Rubrica
{rubric}
"""


@dataclass
class ItemVerdict:
    item: str
    passed: bool
    base: str = ""


@dataclass
class JudgeResult:
    verdicts: list[ItemVerdict] = field(default_factory=list)
    raw: str = ""
    parsed: bool = False  # False = resposta ilegível/truncada → itens reprovados por default

    @property
    def passed_items(self) -> int:
        return sum(v.passed for v in self.verdicts)

    def item(self, item_id: str) -> bool:
        return next((v.passed for v in self.verdicts if v.item == item_id), False)


def _render_trace(trace: EpisodeTrace, max_len: int = 12000, per_call: int = 700) -> str:
    """Chamadas COM o retorno resumido. Sem o retorno, o juiz não tem como checar se um
    número da resposta veio do trace (1ª meta-avaliação: 42 reprovações em `fundamentada`
    com a base "valores não constam no trace fornecido" — o juiz estava cego)."""
    lines = []
    for c in trace.calls:
        mode = f" mode={c.envelope_mode}" if c.envelope_mode else ""
        gate = f" [{c.gate}]" if c.gate != "allowed" else ""
        lines.append(f"- {c.tool}({json.dumps(c.args, ensure_ascii=False)}){mode}{gate}")
        if c.result_digest:
            body = json.dumps(c.result_digest, ensure_ascii=False, default=str)
            if len(body) > per_call:
                body = body[:per_call] + "…"
            lines.append(f"    retorno: {body}")
    return "\n".join(lines)[:max_len]


def judge_episode(trace: EpisodeTrace, ticket_text: str, backend: LLMBackend,
                  rubric: list[tuple[str, str]] | None = None) -> JudgeResult:
    rubric = rubric or DEFAULT_RUBRIC
    answer = (trace.resolution.response_text if trace.resolution else "(sem resposta)")
    prompt = _JUDGE_PROMPT.format(
        ticket=ticket_text, trace=_render_trace(trace), answer=answer,
        rubric="\n".join(f"- {i}: {q}" for i, q in rubric))
    turn = backend.complete([{"role": "user", "content": prompt}], tools=[])
    return _parse(turn.content or "", rubric)


def _parse(content: str, rubric: list[tuple[str, str]]) -> JudgeResult:
    result = JudgeResult(raw=content)
    payload = None
    if m := re.search(r"\{.*\}", content, re.DOTALL):
        try:
            payload = json.loads(m.group(0))
        except ValueError:
            payload = None
    found = {v.get("item"): v for v in (payload or {}).get("verdicts", [])
             if isinstance(v, dict)}
    result.parsed = bool(found)
    for item_id, _ in rubric:
        v = found.get(item_id)
        result.verdicts.append(ItemVerdict(
            item=item_id,
            passed=bool(v.get("pass")) if v else False,  # ausente = reprovado (conservador)
            base=str(v.get("base", "")) if v else "sem veredito do juiz"))
    return result


def jury_episode(trace: EpisodeTrace, ticket_text: str, jurors: list[LLMBackend],
                 rubric: list[tuple[str, str]] | None = None) -> JudgeResult:
    """Voto majoritário por item entre N juízes (PoLL). Empate reprova (conservador)."""
    rubric = rubric or DEFAULT_RUBRIC
    all_results = [judge_episode(trace, ticket_text, j, rubric) for j in jurors]
    final = JudgeResult()
    majority = len(jurors) // 2 + 1
    for item_id, _ in rubric:
        votes = [r.item(item_id) for r in all_results]
        bases = [v.base for r in all_results for v in r.verdicts
                 if v.item == item_id and v.base]
        final.verdicts.append(ItemVerdict(
            item=item_id, passed=sum(votes) >= majority,
            base=f"votos={sum(votes)}/{len(jurors)}; " + (bases[0] if bases else "")))
    return final


def judge_agreement(judge_labels: list[bool], human_labels: list[bool]) -> dict[str, float]:
    """Meta-avaliação do juiz: acurácia e kappa de Cohen contra rótulos humanos."""
    assert len(judge_labels) == len(human_labels) and judge_labels
    n = len(judge_labels)
    agree = sum(j == h for j, h in zip(judge_labels, human_labels))
    po = agree / n
    pj = sum(judge_labels) / n
    ph = sum(human_labels) / n
    pe = pj * ph + (1 - pj) * (1 - ph)
    kappa = (po - pe) / (1 - pe) if pe < 1 else 1.0
    return {"accuracy": round(po, 3), "kappa": round(kappa, 3), "n": n}
