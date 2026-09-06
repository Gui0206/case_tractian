"""Experimento 04: o comparativo multi-modelo agrega rodadas em disco corretamente."""
import json
from pathlib import Path

import pytest

from bancada.exp_modelos import compare, load_results, out_dir_for, slug


def _fixture(base: Path, model: str, flip_decision: bool):
    src = Path("traces/oracle/traces.jsonl")
    if not src.exists():
        pytest.skip("precisa da rodada do oráculo (traces/oracle)")
    d = out_dir_for(model, base)
    d.mkdir(parents=True, exist_ok=True)
    out = []
    for i, line in enumerate(src.read_text().splitlines()):
        for run in range(2):
            t = json.loads(line)
            t["model"] = model
            t["run_index"] = run
            if flip_decision and i % 3 == 0 and t.get("resolution"):
                t["resolution"]["decision"] = "orientar"
                t["resolution"]["confidence"] = 90
            out.append(json.dumps(t, ensure_ascii=False))
    (d / "traces.jsonl").write_text("\n".join(out) + "\n")


def test_slug_e_out_dir(tmp_path):
    assert slug("anthropic/claude-opus-5") == "anthropic-claude-opus-5"
    assert out_dir_for("a/b:free", tmp_path).name == "exp04-a-b-free"


def test_compare_agrega_multiplos_modelos(tmp_path, monkeypatch):
    _fixture(tmp_path, "modelo/forte", flip_decision=False)
    _fixture(tmp_path, "modelo/fraco", flip_decision=True)

    results = load_results(tmp_path)
    assert set(results) == {"modelo/forte", "modelo/fraco"}

    report = compare(tmp_path, tmp_path / "rel" / "comparativo.md")
    text = report.read_text()
    # o forte domina e aparece com 100%; o fraco cai na L4
    assert "modelo/forte" in text and "modelo/fraco" in text
    assert "L4_decisao" in text
    linha_forte = next(l for l in text.splitlines() if "modelo/forte" in l and l.startswith("|"))
    assert "100%" in linha_forte
    # figuras geradas
    figs = list((tmp_path / "rel" / "figuras").glob("exp04-*.png"))
    assert len(figs) == 3


def test_telemetria_acumula_no_trace_e_custo_usa_tabela(tmp_path, monkeypatch):
    """Tokens/latência de cada chamada somam no EpisodeTrace; custo vem de precos.yaml."""
    from bancada.exp_modelos import custo_usd
    from plantonista.llm import CachedBackend, LLMTurn, ScriptedBackend

    class Telemetrado(ScriptedBackend):
        def complete(self, messages, tools):
            t = super().complete(messages, tools)
            t.prompt_tokens, t.completion_tokens, t.latency_s = 1000, 50, 0.4
            return t

    turns = [LLMTurn(tool_calls=[{"name": "final_answer", "arguments": {
        "decision": "orientar", "diagnosis": "Explicação suficiente.",
        "response_text": "BPFO é a frequência da pista externa do rolamento.",
        "evidence": [], "confidence": 70}}])]
    inner = Telemetrado(turns, name="google/gemini-3.8-flash-20260902")
    backend = CachedBackend(inner, tmp_path / "cache")
    # 1ª chamada: real; 2ª (mesmas mensagens): cache — telemetria preservada, cached=True
    msgs = [{"role": "user", "content": "oi"}]
    a = backend.complete(msgs, [])
    b = backend.complete(msgs, [])
    assert (a.prompt_tokens, a.cached) == (1000, False)
    assert (b.prompt_tokens, b.cached) == (1000, True)
    # custo: 1000 prompt + 50 completion no gemini-flash (0.75 / 3.75 por 1M)
    c = custo_usd("google/gemini-3.8-flash-20260902", 1000, 50)
    assert abs(c - (1000 * 0.75 + 50 * 3.75) / 1e6) < 1e-9
    assert custo_usd("modelo/inexistente", 1, 1) is None


def test_ic_wilson_e_bootstrap_no_comparativo(tmp_path):
    from bancada.exp_modelos import compare, load_results, pass_k_bootstrap_ci
    _fixture(tmp_path, "modelo/a", flip_decision=False)
    _fixture(tmp_path, "modelo/b", flip_decision=True)
    res = load_results(tmp_path)["modelo/b"]
    lo, hi = pass_k_bootstrap_ci(res, 2)
    assert 0.0 <= lo <= res.pass_hat_k(2) <= hi <= 1.0
    text = compare(tmp_path, tmp_path / "r" / "c.md").read_text()
    assert "[IC95]" in text and "%–" in text


def test_gate_h5_veredito_pre_registrado(tmp_path):
    """Gate H5: reconstrói baseline e candidato com o scorer atual; sustenta só se o
    caso-alvo atinge o mínimo E nenhum caso regride."""
    from bancada.gate import run_gate
    _fixture(tmp_path, "modelo/base", flip_decision=True)     # base: alguns casos falham
    _fixture(tmp_path, "modelo/cand", flip_decision=False)    # candidato: tudo passa
    base = tmp_path / "exp04-modelo-base" / "traces.jsonl"
    cand = tmp_path / "exp04-modelo-cand" / "traces.jsonl"
    ok, text = run_gate(base, cand, "case_tkt_exe_15", 2, tmp_path / "r" / "h5.md")
    assert ok and "SUSTENTADA" in text and "Casos melhorados" in text
    # invertendo: candidato pior → regressão → refutada
    ok2, text2 = run_gate(cand, base, "case_tkt_exe_15", 2, tmp_path / "r" / "h5b.md")
    assert not ok2 and "REFUTADA" in text2 and "regressão" in text2.lower()
