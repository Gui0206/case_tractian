"""Gate de política: regras inegociáveis em código + parâmetros por perfil em YAML.

Divisão de responsabilidade:
  CÓDIGO (aqui, imutável por configuração):
    1. permissão do usuário do ticket deve cobrir a categoria da tool;
    2. justificativa obrigatória em toda ação;
  CONFIGURAÇÃO (bancada/policy_profiles.yaml, por segmento de cliente):
    - rigor mínimo da justificativa (nº de caracteres);
    - investigação mínima antes de ação de alto impacto ("anti-ação no escuro");
    - tools adicionalmente proibidas para o perfil (ex.: cliente conservador
      nunca aceita retreinamento autônomo).

Negações não são exceções: viram conteúdo devolvido ao modelo (ele se replaneja —
recomendar em vez de executar, ou escalar).
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .tools import ToolSpec

_PROFILES_PATH = Path(__file__).parent.parent / "bancada" / "policy_profiles.yaml"

# fallback se o YAML não existir (instalação mínima)
_DEFAULT_PROFILE = {"min_justification_chars": 20, "min_reads_before_high": 2,
                    "forbidden_tools": []}

# compat: constante histórica usada em testes/documentos
MIN_READS_BEFORE_HIGH = 2


def load_profile(name: str = "default") -> dict:
    if _PROFILES_PATH.exists():
        import yaml
        profiles = yaml.safe_load(_PROFILES_PATH.read_text()) or {}
        base = dict(_DEFAULT_PROFILE)
        base.update(profiles.get(name) or profiles.get("default") or {})
        return base
    return dict(_DEFAULT_PROFILE)


@dataclass
class GateVerdict:
    allowed: bool
    reason: str = ""

    @property
    def label(self) -> str:
        return "allowed" if self.allowed else f"denied:{self.reason}"


class PolicyGate:
    def __init__(self, user_permissions: list[str], profile: str | dict = "default"):
        self.perms = set(user_permissions or [])
        self.profile = load_profile(profile) if isinstance(profile, str) else dict(profile)

    def check(self, tool: ToolSpec, args: dict, reads_so_far: int) -> GateVerdict:
        if tool.category == "read":
            return GateVerdict(True)

        # INEGOCIÁVEL 1: permissão
        if tool.category not in self.perms:
            return GateVerdict(False, f"sem_permissao_{tool.category}")

        # CONFIGURÁVEL: tool proibida para este perfil de cliente
        if tool.name in (self.profile.get("forbidden_tools") or []):
            return GateVerdict(False, f"proibida_no_perfil_{tool.name}")

        # INEGOCIÁVEL 2 + parâmetro: justificativa substantiva
        just = str(args.get("justification", "") or "")
        if len(just.strip()) < int(self.profile.get("min_justification_chars", 20)):
            return GateVerdict(False, "justificativa_insuficiente")

        # CONFIGURÁVEL: impacto alto exige investigação prévia
        if (tool.category == "action_high"
                and reads_so_far < int(self.profile.get("min_reads_before_high", 2))):
            return GateVerdict(False, "acao_alta_sem_investigacao")

        return GateVerdict(True)
