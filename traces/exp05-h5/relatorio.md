# Bancada — google/gemini-3.8-flash-20260902

## Agente: `google/gemini-3.8-flash-20260902`

- Episódios: **85** · pass@1: **94%** [IC95 87%–98%] · pass^5: **76%**
- Casos instáveis (às vezes passa, às vezes não): case_tkt_inv_06, case_tkt_inv_07, case_tkt_exe_12, case_tkt_exe_16
- Decomposição de falhas: L1_trajetoria: 2 · L2_argumentos: 2 · L3_evidencia: 3 · L4_decisao: 2
- Telemetria (85 eps): **26,871 tokens/ep** · **20.5 s/ep** · cache hits: 0

### Escalonamento (matriz 2×2)

| | previsto: resolve | previsto: escala |
|---|---|---|
| **rótulo: resolve** | ✅ 75 | 🟡 sobre-escalonamento: 0 |
| **rótulo: escala** | 🔴 sub-escalonamento: 0 | ✅ 10 |

### Calibração — ECE: **0.3021** · Brier: **0.1642**

| threshold | cobertura | risco | n |
|---|---|---|---|
| ≥0 | 100% | 6% | 85 |
| ≥10 | 100% | 6% | 85 |
| ≥20 | 100% | 6% | 85 |
| ≥30 | 100% | 6% | 85 |
| ≥40 | 100% | 6% | 85 |
| ≥50 | 100% | 6% | 85 |
| ≥60 | 24% | 0% | 20 |
| ≥70 | 24% | 0% | 20 |
| ≥80 | 24% | 0% | 20 |
| ≥90 | 24% | 0% | 20 |
| ≥100 | 0% | 0% | 0 |

### Por caso

| caso | runs | sucessos | camadas que falharam |
|---|---|---|---|
| case_tkt_ctx_01 | 5 | 5 | - |
| case_tkt_ctx_02 | 5 | 5 | - |
| case_tkt_ctx_03 | 5 | 5 | - |
| case_tkt_exe_12 | 5 | 3 | L1_trajetoria, L2_argumentos, L4_decisao |
| case_tkt_exe_13 | 5 | 5 | - |
| case_tkt_exe_14 | 5 | 5 | - |
| case_tkt_exe_15 | 5 | 5 | - |
| case_tkt_exe_16 | 5 | 4 | L3_evidencia |
| case_tkt_inv_04 | 5 | 5 | - |
| case_tkt_inv_05 | 5 | 5 | - |
| case_tkt_inv_06 | 5 | 4 | L3_evidencia |
| case_tkt_inv_07 | 5 | 4 | L3_evidencia |
| case_tkt_inv_08 | 5 | 5 | - |
| case_tkt_inv_09 | 5 | 5 | - |
| case_tkt_inv_10 | 5 | 5 | - |
| case_tkt_inv_11 | 5 | 5 | - |
| case_tkt_inv_11b | 5 | 5 | - |
