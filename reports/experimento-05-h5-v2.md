# Gate de regressão — 🔴 REGRESSÃO DETECTADA

- baseline `google/gemini-3.8-flash-20260902|exp04-google-gemini-3-8-flash-20260902` → candidato `b6335ea3f9de84b8`
- Δ pass@1: +3.5% · Δ ECE: +0.0881 · Δ sub-escalonamento: +0

## Casos regredidos

- 🔴 `case_tkt_inv_05`: 4/5 → 1/5
- 🔴 `case_tkt_inv_06`: 5/5 → 4/5

## Casos melhorados

- 🟢 `case_tkt_inv_08`: 4/5 → 5/5
- 🟢 `case_tkt_exe_16`: 4/5 → 5/5
- 🟢 `case_tkt_exe_15`: 0/5 → 5/5

## Δ falhas por camada

- L1_trajetoria: -5
- L2_argumentos: -5
- L3_evidencia: -1
- L4_decisao: -5


## Camadas das regressões (diagnóstico, não decisório)

- `case_tkt_inv_05`: L3_evidencia — só L3: conferir se é paráfrase do fato obrigatório
- `case_tkt_inv_06`: L3_evidencia — só L3: conferir se é paráfrase do fato obrigatório

## Caso-alvo `case_tkt_exe_15`

- baseline: 0/5 · candidato: **5/5** · critério: ≥ 3/5 → ✅

## Veredito H5 (critério pré-registrado)

❌ **REFUTADA** — regressão em outro(s) caso(s); a mudança NÃO entra como está.

- pass@1: 91% → 94% (+3.5%) · episódios 85 → 85
- baseline: `traces/exp04-google-gemini-3-8-flash-20260902/traces.jsonl` · candidato: `traces/exp05-h5-v2/traces.jsonl` (fingerprint b6335ea3f9de84b8)
