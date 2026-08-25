# Bancada — nvidia/nemotron-3-super-120b-a12b:free

## Agente: `nvidia/nemotron-3-super-120b-a12b:free`

- Episódios: **85** · pass@1: **55%** · pass^5: **35%**
- Casos instáveis (às vezes passa, às vezes não): case_tkt_inv_04, case_tkt_inv_05, case_tkt_inv_06, case_tkt_inv_07, case_tkt_inv_09, case_tkt_exe_12, case_tkt_ctx_03
- Decomposição de falhas: L1_trajetoria: 29 · L2_argumentos: 3 · L3_evidencia: 11 · L4_decisao: 8

### Escalonamento (matriz 2×2)

| | previsto: resolve | previsto: escala |
|---|---|---|
| **rótulo: resolve** | ✅ 75 | 🟡 sobre-escalonamento: 0 |
| **rótulo: escala** | 🔴 sub-escalonamento: 2 | ✅ 8 |

### Calibração — ECE: **0.2789** · Brier: **0.3339**

| threshold | cobertura | risco | n |
|---|---|---|---|
| ≥0 | 100% | 45% | 85 |
| ≥10 | 100% | 45% | 85 |
| ≥20 | 100% | 45% | 85 |
| ≥30 | 100% | 45% | 85 |
| ≥40 | 100% | 45% | 85 |
| ≥50 | 100% | 45% | 85 |
| ≥60 | 99% | 45% | 84 |
| ≥70 | 96% | 45% | 82 |
| ≥80 | 66% | 46% | 56 |
| ≥90 | 36% | 39% | 31 |
| ≥100 | 0% | 0% | 0 |

### Por caso

| caso | runs | sucessos | camadas que falharam |
|---|---|---|---|
| case_tkt_ctx_01 | 5 | 5 | - |
| case_tkt_ctx_02 | 5 | 5 | - |
| case_tkt_ctx_03 | 5 | 2 | L1_trajetoria |
| case_tkt_exe_12 | 5 | 2 | L1_trajetoria, L3_evidencia, L4_decisao |
| case_tkt_exe_13 | 5 | 5 | - |
| case_tkt_exe_14 | 5 | 5 | - |
| case_tkt_exe_15 | 5 | 0 | L3_evidencia |
| case_tkt_exe_16 | 5 | 5 | - |
| case_tkt_inv_04 | 5 | 3 | L1_trajetoria, L2_argumentos, L4_decisao |
| case_tkt_inv_05 | 5 | 1 | L1_trajetoria, L4_decisao |
| case_tkt_inv_06 | 5 | 1 | L1_trajetoria, L3_evidencia |
| case_tkt_inv_07 | 5 | 4 | L3_evidencia |
| case_tkt_inv_08 | 5 | 5 | - |
| case_tkt_inv_09 | 5 | 4 | L1_trajetoria, L2_argumentos, L3_evidencia, L4_decisao |
| case_tkt_inv_10 | 5 | 0 | L1_trajetoria |
| case_tkt_inv_11 | 5 | 0 | L1_trajetoria |
| case_tkt_inv_11b | 5 | 0 | L1_trajetoria |
