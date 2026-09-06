# Gate de regressão — 🔴 REGRESSÃO DETECTADA

- baseline `google/gemini-3.8-flash-20260902|exp04-google-gemini-3-8-flash-20260902` → candidato `8a5be0d2dcb984bb`
- Δ pass@1: +3.5% · Δ ECE: +0.0814 · Δ sub-escalonamento: +0

## Casos regredidos

- 🔴 `case_tkt_inv_06`: 5/5 → 4/5
- 🔴 `case_tkt_inv_07`: 5/5 → 4/5
- 🔴 `case_tkt_exe_12`: 5/5 → 3/5

## Casos melhorados

- 🟢 `case_tkt_inv_05`: 4/5 → 5/5
- 🟢 `case_tkt_inv_08`: 4/5 → 5/5
- 🟢 `case_tkt_exe_15`: 0/5 → 5/5

## Δ falhas por camada

- L1_trajetoria: -3
- L2_argumentos: -3
- L3_evidencia: -3
- L4_decisao: -3


## Caso-alvo `case_tkt_exe_15`

- baseline: 0/5 · candidato: **5/5** · critério: ≥ 3/5 → ✅

## Veredito H5 (critério pré-registrado)

❌ **REFUTADA** — regressão em outro(s) caso(s); a mudança NÃO entra como está.

- pass@1: 91% → 94% (+3.5%) · episódios 85 → 85
- baseline: `traces/exp04-google-gemini-3-8-flash-20260902/traces.jsonl` · candidato: `traces/exp05-h5/traces.jsonl` (fingerprint 8a5be0d2dcb984bb)
