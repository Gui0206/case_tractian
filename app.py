"""Demo do Plantonista — chat de atendimento com painel de inspeção do trace.

    streamlit run app.py

Pré-requisitos: API industrial no ar (make up) e OPENROUTER_API_KEY no .env.
Sem chave, a demo roda em modo "replay": navega pelos episódios já gravados
em traces/openrouter/traces.jsonl — útil para apresentar sem depender de rede.
"""
from __future__ import annotations

import json
from pathlib import Path

import streamlit as st

from plantonista import config
from plantonista.agent import run_episode
from plantonista.llm import LLMBackendError, openrouter_chain
from plantonista.schemas import EpisodeTrace

st.set_page_config(page_title="Plantonista — Tractian × Inteli", layout="wide")

TRACES_PATH = Path("traces/openrouter/traces.jsonl")

MODE_BADGE = {"complete": "🟢", "partial": "🟡", "inconclusive": "🟠",
              "conflict": "🟣", "unavailable": "🔴", None: "⚪"}
DECISION_BADGE = {"orientar": "💬 orientar", "agir": "⚙️ agir", "escalar": "🚨 escalar"}


@st.cache_data
def load_cases() -> list[dict]:
    return json.loads((config.material_dir() / "agent-input" / "cases.json").read_text())


@st.cache_data
def load_recorded() -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    if TRACES_PATH.exists():
        for line in TRACES_PATH.read_text().splitlines():
            t = json.loads(line)
            out.setdefault(t["case_id"], []).append(t)
    return out


def render_trace(trace: dict) -> None:
    st.subheader("🔍 Trace da investigação")
    for c in trace["calls"]:
        badge = MODE_BADGE.get(c.get("envelope_mode"))
        gate = c.get("gate", "allowed")
        title = f"{badge} `{c['tool']}` {c.get('method') or ''} {c.get('path') or ''}"
        if gate != "allowed":
            title += f" — ⛔ {gate}"
        with st.expander(title):
            st.json({"args": c.get("args"), "http_status": c.get("http_status"),
                     "envelope_mode": c.get("envelope_mode"),
                     "resultado": c.get("result_digest")})
    if trace.get("policy_denials"):
        st.warning("Gate de política negou: " + ", ".join(trace["policy_denials"]))
    if trace.get("ungrounded_evidence"):
        st.error("Evidência fabricada removida pelo verificador: "
                 + "; ".join(trace["ungrounded_evidence"]))


def render_resolution(res: dict) -> None:
    st.subheader("📋 Resolução")
    col1, col2 = st.columns(2)
    col1.metric("Decisão", DECISION_BADGE.get(res["decision"], res["decision"]))
    col2.metric("Confiança declarada", f"{res['confidence']}/100")
    st.markdown(f"**Diagnóstico:** {res['diagnosis']}")
    st.info(res["response_text"])
    if res.get("evidence"):
        st.markdown("**Evidências (grounded — cada uma cita uma tool executada):**")
        for ev in res["evidence"]:
            st.markdown(f"- `{ev['tool']}` → {ev['claim']}")


st.title("🛠️ Plantonista")
st.caption("Agente de suporte industrial — Case Tractian × Inteli. "
           "Esquerda: a conversa como o cliente vê. Direita: tudo que o agente fez.")

cases = load_cases()
recorded = load_recorded()
case_by_id = {c["id"]: c for c in cases}

with st.sidebar:
    st.header("Configuração")
    live = st.toggle("Modo ao vivo (LLM real)", value=False,
                     help="Desligado = replay dos episódios gravados do Experimento 02")
    case_id = st.selectbox("Ticket", [c["id"] for c in cases],
                           format_func=lambda cid: f"{cid.replace('case_tkt_', '')} — "
                           f"{case_by_id[cid]['message'][:48]}…")
    case = case_by_id[case_id]
    st.markdown(f"**Empresa:** {case['company_id']}\n\n**Usuário:** {case['user_id']}"
                f"\n\n**Ativo:** {case['asset_id']}")
    if not live:
        runs = recorded.get(case_id, [])
        run_idx = st.selectbox("Execução gravada", list(range(len(runs))),
                               format_func=lambda i: f"run {i}") if runs else None

left, right = st.columns([1, 1])

with left:
    st.subheader("💬 Atendimento")
    st.chat_message("user").write(case["message"])

    if live:
        if st.button("▶️ Atender com o Plantonista", type="primary"):
            try:
                backend = openrouter_chain(cache_dir=Path("traces/demo-cache"))
            except LLMBackendError as exc:
                st.error(str(exc))
                st.stop()
            with st.spinner("Investigando via API industrial…"):
                trace_obj: EpisodeTrace = run_episode(
                    case, backend, config.tractian_api())
            st.session_state["demo_trace"] = json.loads(trace_obj.model_dump_json())
        trace = st.session_state.get("demo_trace")
    else:
        runs = recorded.get(case_id, [])
        trace = runs[run_idx] if runs and run_idx is not None else None
        if trace is None:
            st.info("Sem episódio gravado para este caso — ligue o modo ao vivo.")

    if trace and trace.get("resolution"):
        st.chat_message("assistant").write(trace["resolution"]["response_text"])
        render_resolution(trace["resolution"])

with right:
    if trace:
        render_trace(trace)
        st.caption(f"modelo: {trace.get('model')} · seed: {trace.get('seed')} · "
                   f"término: {trace.get('stop_reason')}")
