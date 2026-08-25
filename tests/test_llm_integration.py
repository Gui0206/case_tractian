"""Integração LLM: config/.env, cache, fallback e throttle — tudo testável sem chave.

O teste live (test_live_smoke) só roda se OPENROUTER_API_KEY existir no ambiente/.env.
"""
import json
import os
from pathlib import Path

import pytest

from plantonista import config
from plantonista.llm import (CachedBackend, FallbackChain, LLMBackendError, LLMTurn,
                             ScriptedBackend)


def test_load_env_parses_and_does_not_override(tmp_path, monkeypatch):
    envfile = tmp_path / ".env"
    envfile.write_text(
        "# comentário\nOPENROUTER_API_KEY=sk-test-123\nLLM_MODELS=modelo/a:free, modelo/b\n"
        "JA_EXISTE=novo\n")
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.delenv("LLM_MODELS", raising=False)
    monkeypatch.setenv("JA_EXISTE", "original")
    config.load_env(envfile)
    assert os.environ["OPENROUTER_API_KEY"] == "sk-test-123"
    assert config.model_chain() == ["modelo/a:free", "modelo/b"]
    assert os.environ["JA_EXISTE"] == "original"  # env real vence o .env


def test_fallback_chain_switches_on_error_and_sticks():
    class Dying:
        name = "morto/modelo"

        def complete(self, messages, tools):
            raise LLMBackendError("rate limit")

    ok = ScriptedBackend([LLMTurn(content="oi"), LLMTurn(content="de novo")], name="vivo")
    chain = FallbackChain([Dying(), ok])
    assert chain.complete([], []).content == "oi"
    assert chain.name == "vivo"
    # segundo turno não tenta o morto de novo (marcado como esgotado)
    assert chain.complete([], []).content == "de novo"


def test_fallback_chain_all_dead_raises():
    class Dying:
        name = "x"

        def complete(self, messages, tools):
            raise LLMBackendError("x")

    with pytest.raises(LLMBackendError):
        FallbackChain([Dying(), Dying()]).complete([], [])


def test_cached_backend_hits_disk_not_model(tmp_path):
    calls = {"n": 0}

    class Counting:
        name = "contador"

        def complete(self, messages, tools):
            calls["n"] += 1
            return LLMTurn(tool_calls=[{"name": "get_asset",
                                        "arguments": {"asset_id": "a1"}}])

    backend = CachedBackend(Counting(), tmp_path / "cache")
    msgs = [{"role": "user", "content": "ticket"}]
    t1 = backend.complete(msgs, [])
    t2 = backend.complete(msgs, [])
    assert calls["n"] == 1  # segunda veio do disco
    assert t1.tool_calls == t2.tool_calls
    # chave inclui o modelo: outro modelo não reusa o cache
    class Counting2(Counting):
        name = "outro-modelo"
    backend2 = CachedBackend(Counting2(), tmp_path / "cache")
    backend2.complete(msgs, [])
    assert calls["n"] == 2


def test_non_retryable_http_error_becomes_backend_error_so_chain_survives():
    """Regressão do bug real de 17/08: modelo 404 no OpenRouter derrubava a cadeia
    inteira porque HTTPStatusError não era capturado pelo FallbackChain."""
    import httpx

    from plantonista.llm import OpenAICompatBackend

    def handler(request):
        return httpx.Response(404, json={"error": "model not found"})

    backend = OpenAICompatBackend("https://fake.local/v1", "modelo/morto:free",
                                  api_key="sk-test", max_retries=0)
    backend._http = httpx.Client(transport=httpx.MockTransport(handler))
    # o erro deve ser LLMBackendError (capturável pela cadeia), não HTTPStatusError
    with pytest.raises(LLMBackendError, match="404"):
        backend.complete([{"role": "user", "content": "oi"}], [])

    ok = ScriptedBackend([LLMTurn(content="sobrevivi")], name="vivo")
    chain = FallbackChain([backend, ok])
    assert chain.complete([{"role": "user", "content": "oi"}], []).content == "sobrevivi"


def test_openrouter_chain_without_key_fails_clearly(monkeypatch, tmp_path):
    from plantonista.llm import openrouter_chain
    for var in ("OPENROUTER_API_KEY", "GROQ_API_KEY", "LLM_API_KEY"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setattr(config, "_find_env", lambda: None)
    with pytest.raises(LLMBackendError, match="OPENROUTER_API_KEY"):
        openrouter_chain()


def test_experiment_resume_skips_done(tmp_path):
    from bancada.experiment import already_done
    traces = tmp_path / "traces.jsonl"
    traces.write_text(json.dumps({"case_id": "case_tkt_ctx_02", "run_index": 0}) + "\n"
                      + json.dumps({"case_id": "case_tkt_ctx_02", "run_index": 1}) + "\n")
    assert already_done(traces) == {("case_tkt_ctx_02", 0), ("case_tkt_ctx_02", 1)}


@pytest.mark.skipif(not config.api_key(), reason="sem OPENROUTER_API_KEY no ambiente/.env")
def test_live_smoke(tmp_path):
    """Com chave presente: 1 caso real de ponta a ponta com LLM de verdade."""
    from bancada.experiment import main
    rc = main(["--smoke", "--out", str(tmp_path / "live")])
    assert rc == 0
    assert (tmp_path / "live" / "traces.jsonl").exists()


def test_cache_salt_isolates_runs(tmp_path):
    """Bug do experimento 01: sem salt, runs repetidos replayavam o cache e o pass^k
    media cache, não estabilidade. Com salts distintos, cada run amostra de novo."""
    calls = {"n": 0}

    class Counting:
        name = "m"

        def complete(self, messages, tools):
            calls["n"] += 1
            return LLMTurn(content=f"resp{calls['n']}")

    msgs = [{"role": "user", "content": "x"}]
    r0 = CachedBackend(Counting(), tmp_path, salt="caso:r0")
    r1 = CachedBackend(Counting(), tmp_path, salt="caso:r1")
    r0.complete(msgs, []); r1.complete(msgs, [])
    assert calls["n"] == 2  # salts diferentes → sem replay entre runs
    r0b = CachedBackend(Counting(), tmp_path, salt="caso:r0")
    r0b.complete(msgs, [])
    assert calls["n"] == 2  # mesmo salt → retomada de run interrompido ainda funciona
