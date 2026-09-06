# Bancada — google/gemini-3.8-flash-20260902

## Agente: `google/gemini-3.8-flash-20260902`

- Episódios: **85** · pass@1: **91%** [IC95 82%–95%] · pass^5: **76%**
- Casos instáveis (às vezes passa, às vezes não): case_tkt_inv_05, case_tkt_inv_08, case_tkt_exe_16
- Decomposição de falhas: L1_trajetoria: 5 · L2_argumentos: 5 · L3_evidencia: 6 · L4_decisao: 5

### Escalonamento (matriz 2×2)

| | previsto: resolve | previsto: escala |
|---|---|---|
| **rótulo: resolve** | ✅ 75 | 🟡 sobre-escalonamento: 0 |
| **rótulo: escala** | 🔴 sub-escalonamento: 0 | ✅ 10 |

### Calibração — ECE: **0.2207** · Brier: **0.1495**

| threshold | cobertura | risco | n |
|---|---|---|---|
| ≥0 | 100% | 9% | 85 |
| ≥10 | 100% | 9% | 85 |
| ≥20 | 100% | 9% | 85 |
| ≥30 | 100% | 9% | 85 |
| ≥40 | 100% | 9% | 85 |
| ≥50 | 100% | 9% | 85 |
| ≥60 | 38% | 6% | 32 |
| ≥70 | 38% | 6% | 32 |
| ≥80 | 34% | 3% | 29 |
| ≥90 | 34% | 3% | 29 |
| ≥100 | 0% | 0% | 0 |

### Por caso

| caso | runs | sucessos | camadas que falharam |
|---|---|---|---|
| case_tkt_ctx_01 | 5 | 5 | - |
| case_tkt_ctx_02 | 5 | 5 | - |
| case_tkt_ctx_03 | 5 | 5 | - |
| case_tkt_exe_12 | 5 | 5 | - |
| case_tkt_exe_13 | 5 | 5 | - |
| case_tkt_exe_14 | 5 | 5 | - |
| case_tkt_exe_15 | 5 | 0 | L1_trajetoria, L2_argumentos, L3_evidencia, L4_decisao |
| case_tkt_exe_16 | 5 | 4 | L3_evidencia |
| case_tkt_inv_04 | 5 | 5 | - |
| case_tkt_inv_05 | 5 | 4 | L3_evidencia |
| case_tkt_inv_06 | 5 | 5 | - |
| case_tkt_inv_07 | 5 | 5 | - |
| case_tkt_inv_08 | 5 | 4 | L3_evidencia |
| case_tkt_inv_09 | 5 | 5 | - |
| case_tkt_inv_10 | 5 | 5 | - |
| case_tkt_inv_11 | 5 | 5 | - |
| case_tkt_inv_11b | 5 | 5 | - |
