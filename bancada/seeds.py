"""Compilador de seeds — encontra, por caso, uma seed que torna o cenário jogável.

Descoberta do experimento 01: sem seed, o modo probabilístico da API é um hash
determinístico de (recurso, categoria) — se `analyses` do C710 cai em `unavailable`,
fica `unavailable` PARA SEMPRE. A trajetória do gabarito (que pressupõe as análises
visíveis) torna-se impossível, e o agente falha por bloqueio de ambiente, não por
incompetência. O material oficial confirma a intenção: "Variações a testar: seed que
força analyses=pending" — cada cenário pressupõe uma seed que produz o modo pretendido.

Este módulo replica a lógica de `api/app/prob.py` (hash SHA-256 → distribuição) e
busca, por força bruta barata, uma seed `"{case_id}-sN"` em que TODOS os recursos das
chamadas obrigatórias do caso resolvem para um modo VISÍVEL (complete/partial/conflict).
Overrides fixos de cenário (ex.: G501 rms=unavailable) vencem qualquer seed e são
respeitados — a degradação intencional do cenário é preservada.
"""
from __future__ import annotations

import hashlib
import json
import re
from functools import lru_cache
from pathlib import Path

from plantonista import config

from .labels import CaseLabel

VISIBLE = {"complete", "partial", "conflict"}
MAX_TRIES = 5000


def _hash01(key: str) -> float:
    h = hashlib.sha256(key.encode()).hexdigest()
    return int(h[:12], 16) / float(0xFFFFFFFFFFFF)


@lru_cache(maxsize=1)
def _seed_config() -> dict:
    path = config.material_dir() / "data" / "seed.json"
    if path.exists():
        return json.loads(path.read_text())
    return {}


def _resolve_mode(resource: str, category: str, seed: str | None) -> str:
    cfg = _seed_config()
    overrides = cfg.get("overrides") or {}
    ov = overrides.get(resource, {})
    if category in ov:
        return ov[category]
    if seed == "complete":
        return "complete"
    if seed == "degraded":
        return "partial"
    distribution = cfg.get("distribution") or {
        "complete": 0.60, "partial": 0.15, "inconclusive": 0.10,
        "conflict": 0.08, "unavailable": 0.07}
    r = _hash01(f"{seed or 'noseed'}|{resource}|{category}")
    cumulative = 0.0
    for mode_name, weight in distribution.items():
        cumulative += weight
        if r < cumulative:
            return mode_name
    return "complete"


def _constraints_for(label: CaseLabel, asset_id: str) -> list[tuple[str, str]]:
    """Extrai (resource, category) de cada chamada obrigatória de leitura."""
    out: list[tuple[str, str]] = []
    for group in label.required_calls:
        alternatives = group if isinstance(group, list) else [group]
        method, path = alternatives[0]
        if method != "GET":
            continue
        if m := re.fullmatch(r"/assets/([^/]+)", path):
            out.append((m.group(1), "asset"))
        elif m := re.fullmatch(r"/assets/([^/]+)/analyses", path):
            out.append((m.group(1), "analyses"))
        elif re.fullmatch(r"/analyses/[^/]+", path):
            out.append((asset_id, "analyses"))  # detalhe usa o asset da análise
        elif m := re.fullmatch(r"/assets/([^/]+)/baseline", path):
            out.append((m.group(1), "baseline"))
        elif m := re.fullmatch(r"/assets/([^/]+)/rms", path):
            out.append((m.group(1), "rms"))
        elif m := re.fullmatch(r"/assets/([^/]+)/spectrum", path):
            out.append((m.group(1), "spectrum"))
        elif m := re.fullmatch(r"/assets/([^/]+)/data-quality", path):
            out.append((m.group(1), "data_quality"))
        elif m := re.fullmatch(r"/models/([^/]+)", path):
            out.append((m.group(1), "model"))
        # knowledge é categoria estável (nunca some por inteiro): sem constraint
    return out


def _has_override(resource: str, category: str) -> bool:
    ov = (_seed_config().get("overrides") or {}).get(resource, {})
    return category in ov


def find_seed(label: CaseLabel, asset_id: str) -> str | None:
    """Menor seed '{case_id}-sN' em que todo recurso obrigatório SEM override é visível.

    Retorna None se não houver constraints (qualquer seed serve) — o chamador usa None
    e mantém o determinismo nativo da API.
    """
    constraints = [(r, c) for r, c in _constraints_for(label, asset_id)
                   if not _has_override(r, c)]
    if not constraints:
        return None
    for k in range(MAX_TRIES):
        seed = f"{label.case_id}-s{k}"
        if all(_resolve_mode(r, c, seed) in VISIBLE for r, c in constraints):
            return seed
    raise RuntimeError(f"nenhuma seed viável em {MAX_TRIES} tentativas para {label.case_id}")
