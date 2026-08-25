"""Configuração via .env — o único gesto do usuário é colocar a chave lá.

.env (na raiz do projeto):
    OPENROUTER_API_KEY=sk-or-v1-...
    # opcionais:
    # LLM_MODELS=qwen/qwen3-235b-a22b:free,deepseek/deepseek-chat-v3-0324:free
    # LLM_MIN_INTERVAL=3.0        # segundos entre requests (rate limit do free tier)
    # LLM_TEMPERATURE=0.0
    # TRACTIAN_API=http://localhost:8000
    # TRACTIAN_MATERIAL=~/projeto/tractian-material
"""
from __future__ import annotations

import os
from pathlib import Path

OPENROUTER_BASE = "https://openrouter.ai/api/v1"

# Cadeia de fallback: modelos gratuitos com tool calling VERIFICADO em 17/08/2026
# (testados com chamada real de tool calling no OpenRouter). Endpoints :free são
# voláteis — se todos derem 404, liste os atuais em https://openrouter.ai/models?q=free
# e sobrescreva via LLM_MODELS no .env.
DEFAULT_MODELS = [
    "nvidia/nemotron-3-super-120b-a12b:free",
    "openai/gpt-oss-20b:free",
    "nvidia/nemotron-3-ultra-550b-a55b:free",
]


def load_env(path: Path | None = None) -> None:
    """Parser simples de .env (KEY=VALUE, ignora comentários). Não sobrescreve env já setado."""
    env_path = path or _find_env()
    if env_path is None or not env_path.exists():
        return
    for line in env_path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key, value = key.strip(), value.strip().strip("'\"")
        if key and key not in os.environ:
            os.environ[key] = value


def _find_env() -> Path | None:
    """Procura .env na raiz do projeto e no diretório atual."""
    candidates = [Path(__file__).parent.parent / ".env", Path.cwd() / ".env"]
    for c in candidates:
        if c.exists():
            return c
    return None


def api_key() -> str | None:
    load_env()
    return (os.getenv("OPENROUTER_API_KEY") or os.getenv("GROQ_API_KEY")
            or os.getenv("LLM_API_KEY"))


def model_chain() -> list[str]:
    load_env()
    raw = os.getenv("LLM_MODELS")
    return [m.strip() for m in raw.split(",") if m.strip()] if raw else list(DEFAULT_MODELS)


def min_interval() -> float:
    load_env()
    return float(os.getenv("LLM_MIN_INTERVAL", "3.0"))


def temperature() -> float:
    load_env()
    return float(os.getenv("LLM_TEMPERATURE", "0.0"))


def tractian_api() -> str:
    load_env()
    return os.getenv("TRACTIAN_API", "http://localhost:8000")


def material_dir() -> Path:
    load_env()
    raw = os.getenv("TRACTIAN_MATERIAL", str(Path.home() / "projeto" / "tractian-material"))
    return Path(raw).expanduser()
