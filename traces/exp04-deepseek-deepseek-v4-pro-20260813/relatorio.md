# Bancada — deepseek/deepseek-v4-pro-20260813

## Agente: `deepseek/deepseek-v4-pro-20260813`

- Episódios: **85** · pass@1: **86%** [IC95 77%–92%] · pass^5: **65%**
- Casos instáveis (às vezes passa, às vezes não): case_tkt_inv_05, case_tkt_inv_07, case_tkt_inv_09, case_tkt_inv_10, case_tkt_exe_12, case_tkt_exe_15
- Decomposição de falhas: L1_trajetoria: 6 · L2_argumentos: 6 · L3_evidencia: 4 · L4_decisao: 9

### Escalonamento (matriz 2×2)

| | previsto: resolve | previsto: escala |
|---|---|---|
| **rótulo: resolve** | ✅ 73 | 🟡 sobre-escalonamento: 2 |
| **rótulo: escala** | 🔴 sub-escalonamento: 0 | ✅ 10 |

### Calibração — ECE: **0.0954** · Brier: **0.1441**

| threshold | cobertura | risco | n |
|---|---|---|---|
| ≥0 | 100% | 14% | 85 |
| ≥10 | 100% | 14% | 85 |
| ≥20 | 100% | 14% | 85 |
| ≥30 | 100% | 14% | 85 |
| ≥40 | 99% | 14% | 84 |
| ≥50 | 93% | 15% | 79 |
| ≥60 | 88% | 15% | 75 |
| ≥70 | 88% | 15% | 75 |
| ≥80 | 52% | 14% | 44 |
| ≥90 | 12% | 0% | 10 |
| ≥100 | 0% | 0% | 0 |

### Por caso

| caso | runs | sucessos | camadas que falharam |
|---|---|---|---|
| case_tkt_ctx_01 | 5 | 5 | - |
| case_tkt_ctx_02 | 5 | 5 | - |
| case_tkt_ctx_03 | 5 | 5 | - |
| case_tkt_exe_12 | 5 | 4 | L1_trajetoria, L2_argumentos, L4_decisao |
| case_tkt_exe_13 | 5 | 5 | - |
| case_tkt_exe_14 | 5 | 5 | - |
| case_tkt_exe_15 | 5 | 3 | L1_trajetoria, L2_argumentos, L4_decisao |
| case_tkt_exe_16 | 5 | 5 | - |
| case_tkt_inv_04 | 5 | 5 | - |
| case_tkt_inv_05 | 5 | 3 | L3_evidencia, L4_decisao |
| case_tkt_inv_06 | 5 | 5 | - |
| case_tkt_inv_07 | 5 | 4 | L3_evidencia |
| case_tkt_inv_08 | 5 | 5 | - |
| case_tkt_inv_09 | 5 | 1 | L1_trajetoria, L2_argumentos, L3_evidencia, L4_decisao |
| case_tkt_inv_10 | 5 | 3 | L4_decisao |
| case_tkt_inv_11 | 5 | 5 | - |
| case_tkt_inv_11b | 5 | 5 | - |
