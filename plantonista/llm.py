"""Backends de LLM plugáveis.

- OpenAICompatBackend: qualquer endpoint /chat/completions (OpenRouter, Groq, Ollama).
  Chave via env: OPENROUTER_API_KEY | GROQ_API_KEY | LLM_API_KEY.
- ScriptedBackend: sequência determinística de turnos — usada nos testes e na
  validação do harness (agentes oracle/quebrados). Sem rede, sem custo.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol


@dataclass
class LLMTurn:
    """Um turno do 'modelo': ou tool_calls, ou texto final (sem tools)."""

    tool_calls: list[dict[str, Any]] = field(default_factory=list)  # [{name, arguments}]
    content: str | None = None
    # telemetria (Exp04+): custo/latência por chamada; None em backends scriptados
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    latency_s: float | None = None
    cached: bool = False


class LLMBackend(Protocol):
    name: str

    def complete(self, messages: list[dict[str, Any]],
                 tools: list[dict[str, Any]]) -> LLMTurn: ...


class ScriptedBackend:
    """Reproduz um roteiro. Cada chamada consome o próximo turno."""

    def __init__(self, turns: list[LLMTurn], name: str = "scripted"):
        self.name = name
        self._turns = list(turns)
        self._i = 0

    def complete(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]]) -> LLMTurn:
        if self._i >= len(self._turns):
            # roteiro esgotado: encerra com escalonamento defensivo
            return LLMTurn(tool_calls=[{
                "name": "final_answer",
                "arguments": {"decision": "escalar",
                              "diagnosis": "Roteiro esgotado sem conclusão.",
                              "response_text": "Encaminhando o caso para análise humana por segurança.",
                              "confidence": 10},
            }])
        turn = self._turns[self._i]
        self._i += 1
        return turn


class OpenAICompatBackend:
    """Endpoint OpenAI-compatível. Ex.:
    OpenRouter: base_url=https://openrouter.ai/api/v1, model=qwen/qwen3-235b-a22b:free
    Groq:       base_url=https://api.groq.com/openai/v1, model=llama-3.3-70b-versatile
    Ollama:     base_url=http://localhost:11434/v1,      model=qwen3:32b

    Robustez embutida:
    - throttle: intervalo mínimo entre requests (free tier tem RPM baixo);
    - retry com backoff exponencial em 429/5xx/timeout (até `max_retries`);
    - depois disso, levanta LLMBackendError — o FallbackChain troca de modelo.
    """

    RETRYABLE = {429, 500, 502, 503, 524}

    def __init__(self, base_url: str, model: str, api_key: str | None = None,
                 temperature: float = 0.0, timeout: float = 120.0,
                 min_interval: float = 0.0, max_retries: int = 3,
                 max_tokens: int | None = None):
        import httpx

        self.name = model
        # teto de saída: explícito > env LLM_MAX_TOKENS > 4096. Modelos com raciocínio
        # oculto (ex.: gemini-3.8-flash) CONSOMEM esse teto pensando — teto baixo trunca
        # a resposta visível (achado do Exp. juiz: JSON cortado → tudo "reprovado").
        self.max_tokens = int(max_tokens or os.getenv("LLM_MAX_TOKENS", "4096"))
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.temperature = temperature
        self.min_interval = min_interval
        self.max_retries = max_retries
        self.api_key = api_key or os.getenv("LLM_API_KEY") or os.getenv(
            "OPENROUTER_API_KEY") or os.getenv("GROQ_API_KEY")
        self._http = httpx.Client(timeout=timeout)
        self._last_request_at = 0.0

    # Throttle GLOBAL por endpoint (thread-safe): o rate limit é do provedor, não da
    # instância — com episódios em paralelo, todos os backends do mesmo endpoint
    # compartilham a mesma fila de intervalos.
    _throttles: "dict[str, list]" = {}
    _throttles_lock = None

    def _throttle(self) -> None:
        import threading
        import time
        if self.min_interval <= 0:
            return
        cls = OpenAICompatBackend
        if cls._throttles_lock is None:
            cls._throttles_lock = threading.Lock()
        with cls._throttles_lock:
            slot = cls._throttles.setdefault(self.base_url, [time.monotonic()])
            now = time.monotonic()
            wait = slot[0] - now
            slot[0] = max(now, slot[0]) + self.min_interval
        if wait > 0:
            time.sleep(wait)

    def complete(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]]) -> LLMTurn:
        import time

        import httpx

        headers = {"content-type": "application/json"}
        if self.api_key:
            headers["authorization"] = f"Bearer {self.api_key}"
        # max_tokens explícito: sem ele o OpenRouter assume o teto do modelo
        # (ex.: 65k) e PRÉ-COBRA esse teto do crédito — com saldo baixo, a
        # chamada é recusada com HTTP 402 antes mesmo de rodar (achado do Exp04).
        # 4096 cobre com folga a maior final_answer observada nos traces.
        payload = {"model": self.model, "messages": messages, "tools": tools,
                   "temperature": self.temperature, "max_tokens": self.max_tokens}

        last_err: Exception | None = None
        for attempt in range(self.max_retries + 1):
            self._throttle()
            try:
                t0 = time.monotonic()
                resp = self._http.post(f"{self.base_url}/chat/completions",
                                       json=payload, headers=headers)
                latency = time.monotonic() - t0
                if resp.status_code in self.RETRYABLE:
                    last_err = LLMBackendError(f"HTTP {resp.status_code} de {self.model}")
                    time.sleep(min(2 ** attempt * 2.0, 30.0))
                    continue
                if resp.status_code >= 400:
                    # erro NÃO-retryable (404 modelo inexistente, 401 chave inválida...):
                    # falha terminal imediata — o FallbackChain troca de modelo.
                    raise LLMBackendError(
                        f"HTTP {resp.status_code} de {self.model}: {resp.text[:200]}")
                body = resp.json()
                if "choices" not in body or not body["choices"]:
                    raise LLMBackendError(f"resposta sem choices: {str(body)[:200]}")
                msg = body["choices"][0]["message"]
                turn = self._parse(msg)
                usage = body.get("usage") or {}
                turn.prompt_tokens = usage.get("prompt_tokens")
                turn.completion_tokens = usage.get("completion_tokens")
                turn.latency_s = round(latency, 3)
                return turn
            except (httpx.TimeoutException, httpx.TransportError) as exc:
                last_err = exc
                time.sleep(min(2 ** attempt * 2.0, 30.0))
        raise LLMBackendError(f"{self.model} esgotou retries: {last_err}")

    @staticmethod
    def _parse(msg: dict[str, Any]) -> LLMTurn:
        calls = []
        for tc in msg.get("tool_calls") or []:
            fn = tc.get("function", {})
            try:
                args = json.loads(fn.get("arguments") or "{}")
            except ValueError:
                args = {"_malformed": fn.get("arguments")}
            calls.append({"name": fn.get("name"), "arguments": args})
        return LLMTurn(tool_calls=calls, content=msg.get("content"))


class LLMBackendError(RuntimeError):
    """Falha terminal de um backend (após retries)."""


class FallbackChain:
    """Tenta uma cadeia de backends em ordem; o primeiro que responder vence.

    Um backend que falha (LLMBackendError) é marcado como esgotado para o RESTO
    do episódio — evita bater de novo num modelo em rate limit a cada turno.
    """

    def __init__(self, backends: list[LLMBackend]):
        if not backends:
            raise ValueError("cadeia vazia")
        self._backends = list(backends)
        self._dead: set[int] = set()
        self.name = backends[0].name

    def complete(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]]) -> LLMTurn:
        last_err: Exception | None = None
        for i, backend in enumerate(self._backends):
            if i in self._dead:
                continue
            try:
                turn = backend.complete(messages, tools)
                self.name = backend.name  # registra qual modelo respondeu de fato
                return turn
            except LLMBackendError as exc:
                self._dead.add(i)
                last_err = exc
        raise LLMBackendError(f"todos os modelos da cadeia falharam: {last_err}")


class CachedBackend:
    """Cache em disco por (modelo, mensagens, tools) — rodada repetida sai de graça.

    Útil para retomar experimentos interrompidos por rate limit e para re-rodar a
    Bancada sobre os mesmos episódios sem custo. A chave inclui o nome do modelo,
    então trocar de modelo nunca reaproveita cache indevidamente.
    """

    def __init__(self, wrapped: LLMBackend, cache_dir: "Path", salt: str = ""):
        from pathlib import Path

        self._wrapped = wrapped
        self._dir = Path(cache_dir)
        self._dir.mkdir(parents=True, exist_ok=True)
        # salt por (caso, run): sem ele, execuções repetidas do mesmo caso replayam
        # o cache e o pass^k mede cache, não estabilidade do modelo (bug do exp. 01)
        self._salt = salt

    @property
    def name(self) -> str:
        return self._wrapped.name

    def _key(self, messages, tools) -> str:
        import hashlib
        blob = json.dumps({"model": self._wrapped.name, "salt": self._salt,
                           "messages": messages, "tools": tools},
                          sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(blob.encode()).hexdigest()

    def complete(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]]) -> LLMTurn:
        path = self._dir / f"{self._key(messages, tools)}.json"
        if path.exists():
            data = json.loads(path.read_text())
            return LLMTurn(tool_calls=data["tool_calls"], content=data.get("content"),
                           prompt_tokens=data.get("prompt_tokens"),
                           completion_tokens=data.get("completion_tokens"),
                           latency_s=data.get("latency_s"), cached=True)
        turn = self._wrapped.complete(messages, tools)
        path.write_text(json.dumps(
            {"tool_calls": turn.tool_calls, "content": turn.content,
             "prompt_tokens": turn.prompt_tokens,
             "completion_tokens": turn.completion_tokens,
             "latency_s": turn.latency_s}, ensure_ascii=False))
        return turn


def openrouter_chain(*, cache_dir: "Path | None" = None,
                     models: list[str] | None = None, salt: str = "",
                     max_tokens: int | None = None) -> LLMBackend:
    """Fábrica pronta: cadeia OpenRouter com throttle, retry, fallback e cache.

    Uso: exporte OPENROUTER_API_KEY (ou coloque no .env) e chame openrouter_chain().
    """
    from . import config

    key = config.api_key()
    if not key:
        raise LLMBackendError(
            "OPENROUTER_API_KEY não encontrada. Crie um .env na raiz do projeto "
            "(veja .env.example) ou exporte a variável.")
    chain = FallbackChain([
        OpenAICompatBackend(config.OPENROUTER_BASE, m, api_key=key,
                            temperature=config.temperature(),
                            min_interval=config.min_interval(),
                            max_tokens=max_tokens)
        for m in (models or config.model_chain())
    ])
    return CachedBackend(chain, cache_dir, salt=salt) if cache_dir else chain
