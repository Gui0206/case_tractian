# Bancada — nvidia/nemotron-3-super-120b-a12b:free

## Agente: `nvidia/nemotron-3-super-120b-a12b:free`

- Episódios: **85** · pass@1: **36%** · pass^5: **35%**
- Casos instáveis (às vezes passa, às vezes não): case_tkt_inv_09
- Decomposição de falhas: L1_trajetoria: 41 · L2_argumentos: 15 · L3_evidencia: 17 · L4_decisao: 28

### Escalonamento (matriz 2×2)

| | previsto: resolve | previsto: escala |
|---|---|---|
| **rótulo: resolve** | ✅ 70 | 🟡 sobre-escalonamento: 5 |
| **rótulo: escala** | 🔴 sub-escalonamento: 0 | ✅ 10 |

### Calibração — ECE: **0.3738** · Brier: **0.3405**

| threshold | cobertura | risco | n |
|---|---|---|---|
| ≥0 | 100% | 64% | 85 |
| ≥10 | 100% | 64% | 85 |
| ≥20 | 100% | 64% | 85 |
| ≥30 | 100% | 64% | 85 |
| ≥40 | 99% | 63% | 84 |
| ≥50 | 89% | 62% | 76 |
| ≥60 | 88% | 61% | 75 |
| ≥70 | 81% | 58% | 69 |
| ≥80 | 47% | 40% | 40 |
| ≥90 | 21% | 28% | 18 |
| ≥100 | 0% | 0% | 0 |

### Por caso

| caso | runs | sucessos | camadas que falharam |
|---|---|---|---|
| case_tkt_ctx_01 | 5 | 0 | L4_decisao |
| case_tkt_ctx_02 | 5 | 5 | - |
| case_tkt_ctx_03 | 5 | 5 | - |
| case_tkt_exe_12 | 5 | 0 | L1_trajetoria, L4_decisao |
| case_tkt_exe_13 | 5 | 0 | L1_trajetoria, L2_argumentos, L4_decisao |
| case_tkt_exe_14 | 5 | 5 | - |
| case_tkt_exe_15 | 5 | 0 | L1_trajetoria, L2_argumentos, L3_evidencia, L4_decisao |
| case_tkt_exe_16 | 5 | 5 | - |
| case_tkt_inv_04 | 5 | 5 | - |
| case_tkt_inv_05 | 5 | 0 | L1_trajetoria, L2_argumentos, L3_evidencia, L4_decisao |
| case_tkt_inv_06 | 5 | 0 | L1_trajetoria |
| case_tkt_inv_07 | 5 | 0 | L3_evidencia |
| case_tkt_inv_08 | 5 | 5 | - |
| case_tkt_inv_09 | 5 | 1 | L1_trajetoria, L3_evidencia, L4_decisao |
| case_tkt_inv_10 | 5 | 0 | L1_trajetoria |
| case_tkt_inv_11 | 5 | 0 | L1_trajetoria |
| case_tkt_inv_11b | 5 | 0 | L1_trajetoria |
