"""Gerador assistido de labels — escala o gabarito além da curadoria manual.

Fluxo (o humano continua dono do rótulo; só o RASCUNHO é automatizado):
  1. você escreve o cenário novo em texto (objetivo, política, resolução esperada);
  2. um LLM propõe o label no formato do labels.yaml;
  3. o rascunho é salvo em `labels-propostos/<case_id>.yaml` com cabeçalho REVISAR;
  4. você revisa, ajusta e move para labels.yaml — nunca entra automático.

Uso:
    from plantonista.llm import openrouter_chain
    from bancada.label_gen import propose_label
    propose_label("case_novo_01", scenario_text, openrouter_chain())
"""
from __future__ import annotations

import re
from pathlib import Path

import yaml

from plantonista.llm import LLMBackend

PROPOSED_DIR = Path(__file__).parent / "labels-propostos"

_PROMPT = """Você compila cenários de teste de um agente de suporte industrial em labels
de avaliação. Dado o cenário abaixo, produza APENAS um YAML com esta estrutura exata:

{case_id}:
  decision: orientar|agir|escalar
  required_calls:        # chamadas mínimas; use [[MET, PATH], [MET, PATH]] p/ alternativas equivalentes
    - [GET, /assets/ID]
  expected_action: null  # ou o nome da tool de ação que caracteriza "agir"
  required_facts:        # grupos; a resposta deve conter >=1 alternativa de CADA grupo
    - [palavra1, sinonimo1]
  escalate_ok: false

Regras: decision vem da resolução esperada; required_calls só o essencial (superset match
permite extras); required_facts são FATOS comunicáveis, com sinônimos prováveis, em
minúsculas sem acento. Não invente endpoints fora do contrato da API.

## Cenário
{scenario}
"""


def propose_label(case_id: str, scenario_text: str, backend: LLMBackend,
                  out_dir: Path | None = None) -> Path:
    out_dir = out_dir or PROPOSED_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    turn = backend.complete(
        [{"role": "user", "content": _PROMPT.format(case_id=case_id,
                                                    scenario=scenario_text)}],
        tools=[])
    raw = _extract_yaml(turn.content or "")
    parsed = yaml.safe_load(raw)  # valida sintaxe antes de salvar
    if not isinstance(parsed, dict) or case_id not in parsed:
        raise ValueError(f"proposta inválida do modelo para {case_id}: {raw[:200]}")
    _validate_structure(parsed[case_id])
    path = out_dir / f"{case_id}.yaml"
    path.write_text(
        "# PROPOSTA GERADA POR LLM — REVISAR ANTES DE MOVER PARA labels.yaml\n"
        "# Cheque: decision confere com o cenário? calls existem no contrato? "
        "facts têm sinônimos razoáveis?\n" + raw.strip() + "\n")
    return path


def _extract_yaml(content: str) -> str:
    if m := re.search(r"```(?:yaml)?\n(.*?)```", content, re.DOTALL):
        return m.group(1)
    return content


def _validate_structure(d: dict) -> None:
    assert d.get("decision") in ("orientar", "agir", "escalar"), "decision inválida"
    assert isinstance(d.get("required_calls"), list), "required_calls deve ser lista"
    assert isinstance(d.get("required_facts"), list), "required_facts deve ser lista"
