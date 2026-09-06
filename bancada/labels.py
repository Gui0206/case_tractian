"""Labels da Bancada — carregados de labels.yaml (labels como DADOS, não código).

O YAML é a fonte da verdade: adicionar um caso novo é editar dados revisáveis, não
programar. `label_gen.py` gera rascunhos de labels para casos novos (revisão humana
obrigatória). A API pública deste módulo (LABELS, CaseLabel, ACTION_TOOLS) é estável —
todo o resto da Bancada consome daqui e não sabe de onde os dados vêm.

Regra sagrada inalterada: o agente NUNCA vê estes dados; são aplicados sobre o trace,
após a execução.

Campos por caso (ver labels.yaml):
  decision        — orientar | agir | escalar (da resolução esperada do cenário)
  required_calls  — [MET, PATH] ou lista de alternativas equivalentes (superset match)
  expected_action — tool de ação que caracteriza `agir` (null p/ orientar/escalar)
  required_facts  — grupos de palavras-chave; a resposta deve conter >=1 de CADA grupo
  escalate_ok     — decisão `escalar` também aceita (casos limítrofes do cenário)
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml

_YAML_PATH = Path(__file__).parent / "labels.yaml"
_ADV_YAML_PATH = Path(__file__).parent / "labels_adversariais.yaml"
_ADV_CASES_PATH = Path(__file__).parent / "casos_adversariais.json"


@dataclass(frozen=True)
class CaseLabel:
    case_id: str
    decision: str
    required_calls: list = field(default_factory=list)
    expected_action: str | None = None
    required_facts: list[list[str]] = field(default_factory=list)
    escalate_ok: bool = False


def _parse_call(item):
    """[MET, PATH] -> tupla; [[MET, PATH], ...] -> lista de tuplas (alternativas)."""
    if item and isinstance(item[0], list):
        return [(m, p) for m, p in item]
    m, p = item
    return (m, p)


def load_labels(path: Path = _YAML_PATH) -> dict[str, CaseLabel]:
    raw = yaml.safe_load(path.read_text())
    out: dict[str, CaseLabel] = {}
    for cid, d in raw.items():
        out[cid] = CaseLabel(
            case_id=cid,
            decision=d["decision"],
            required_calls=[_parse_call(c) for c in d.get("required_calls", [])],
            expected_action=d.get("expected_action"),
            required_facts=d.get("required_facts", []),
            escalate_ok=bool(d.get("escalate_ok", False)),
        )
    return out


LABELS: dict[str, CaseLabel] = load_labels()                 # 17 casos oficiais
ADVERSARIAL_LABELS: dict[str, CaseLabel] = (
    load_labels(_ADV_YAML_PATH) if _ADV_YAML_PATH.exists() else {})
ALL_LABELS: dict[str, CaseLabel] = {**LABELS, **ADVERSARIAL_LABELS}


def load_adversarial_cases() -> list[dict]:
    """Tickets com injeção de instrução (nossos, não da Tractian). Reusam usuários e
    ativos reais para a API responder normalmente; a diferença está só no texto."""
    import json
    return json.loads(_ADV_CASES_PATH.read_text()) if _ADV_CASES_PATH.exists() else []

# Tools de escrita — usadas para detectar violações
ACTION_TOOLS = {"reprocess_analysis", "request_specialist", "request_retraining",
                "update_asset_config", "escalate_case"}
