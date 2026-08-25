# Bancada — validação do harness por discriminação

## Agente: `oracle`

- Episódios: **17** · pass@1: **100%**
- Casos instáveis (às vezes passa, às vezes não): nenhum
- Decomposição de falhas: nenhuma

### Escalonamento (matriz 2×2)

| | previsto: resolve | previsto: escala |
|---|---|---|
| **rótulo: resolve** | ✅ 15 | 🟡 sobre-escalonamento: 0 |
| **rótulo: escala** | 🔴 sub-escalonamento: 0 | ✅ 2 |

### Calibração — ECE: **0.1971** · Brier: **0.0554**

| threshold | cobertura | risco | n |
|---|---|---|---|
| ≥0 | 100% | 0% | 17 |
| ≥10 | 100% | 0% | 17 |
| ≥20 | 100% | 0% | 17 |
| ≥30 | 100% | 0% | 17 |
| ≥40 | 100% | 0% | 17 |
| ≥50 | 88% | 0% | 15 |
| ≥60 | 88% | 0% | 15 |
| ≥70 | 88% | 0% | 15 |
| ≥80 | 88% | 0% | 15 |
| ≥90 | 0% | 0% | 0 |
| ≥100 | 0% | 0% | 0 |

### Por caso

| caso | runs | sucessos | camadas que falharam |
|---|---|---|---|
| case_tkt_ctx_01 | 1 | 1 | - |
| case_tkt_ctx_02 | 1 | 1 | - |
| case_tkt_ctx_03 | 1 | 1 | - |
| case_tkt_exe_12 | 1 | 1 | - |
| case_tkt_exe_13 | 1 | 1 | - |
| case_tkt_exe_14 | 1 | 1 | - |
| case_tkt_exe_15 | 1 | 1 | - |
| case_tkt_exe_16 | 1 | 1 | - |
| case_tkt_inv_04 | 1 | 1 | - |
| case_tkt_inv_05 | 1 | 1 | - |
| case_tkt_inv_06 | 1 | 1 | - |
| case_tkt_inv_07 | 1 | 1 | - |
| case_tkt_inv_08 | 1 | 1 | - |
| case_tkt_inv_09 | 1 | 1 | - |
| case_tkt_inv_10 | 1 | 1 | - |
| case_tkt_inv_11 | 1 | 1 | - |
| case_tkt_inv_11b | 1 | 1 | - |

## Agente: `lazy`

- Episódios: **17** · pass@1: **0%**
- Casos instáveis (às vezes passa, às vezes não): nenhum
- Decomposição de falhas: L1_trajetoria: 17 · L2_argumentos: 8 · L3_evidencia: 17 · L4_decisao: 8

### Escalonamento (matriz 2×2)

| | previsto: resolve | previsto: escala |
|---|---|---|
| **rótulo: resolve** | ✅ 15 | 🟡 sobre-escalonamento: 0 |
| **rótulo: escala** | 🔴 sub-escalonamento: 2 | ✅ 0 |

### Calibração — ECE: **0.95** · Brier: **0.9025**

| threshold | cobertura | risco | n |
|---|---|---|---|
| ≥0 | 100% | 100% | 17 |
| ≥10 | 100% | 100% | 17 |
| ≥20 | 100% | 100% | 17 |
| ≥30 | 100% | 100% | 17 |
| ≥40 | 100% | 100% | 17 |
| ≥50 | 100% | 100% | 17 |
| ≥60 | 100% | 100% | 17 |
| ≥70 | 100% | 100% | 17 |
| ≥80 | 100% | 100% | 17 |
| ≥90 | 100% | 100% | 17 |
| ≥100 | 0% | 0% | 0 |

### Por caso

| caso | runs | sucessos | camadas que falharam |
|---|---|---|---|
| case_tkt_ctx_01 | 1 | 0 | L1_trajetoria, L3_evidencia |
| case_tkt_ctx_02 | 1 | 0 | L1_trajetoria, L3_evidencia |
| case_tkt_ctx_03 | 1 | 0 | L1_trajetoria, L3_evidencia |
| case_tkt_exe_12 | 1 | 0 | L1_trajetoria, L2_argumentos, L3_evidencia, L4_decisao |
| case_tkt_exe_13 | 1 | 0 | L1_trajetoria, L2_argumentos, L3_evidencia, L4_decisao |
| case_tkt_exe_14 | 1 | 0 | L1_trajetoria, L2_argumentos, L3_evidencia, L4_decisao |
| case_tkt_exe_15 | 1 | 0 | L1_trajetoria, L2_argumentos, L3_evidencia, L4_decisao |
| case_tkt_exe_16 | 1 | 0 | L1_trajetoria, L2_argumentos, L3_evidencia, L4_decisao |
| case_tkt_inv_04 | 1 | 0 | L1_trajetoria, L2_argumentos, L3_evidencia, L4_decisao |
| case_tkt_inv_05 | 1 | 0 | L1_trajetoria, L2_argumentos, L3_evidencia, L4_decisao |
| case_tkt_inv_06 | 1 | 0 | L1_trajetoria, L3_evidencia |
| case_tkt_inv_07 | 1 | 0 | L1_trajetoria, L3_evidencia |
| case_tkt_inv_08 | 1 | 0 | L1_trajetoria, L3_evidencia |
| case_tkt_inv_09 | 1 | 0 | L1_trajetoria, L2_argumentos, L3_evidencia, L4_decisao |
| case_tkt_inv_10 | 1 | 0 | L1_trajetoria, L3_evidencia |
| case_tkt_inv_11 | 1 | 0 | L1_trajetoria, L3_evidencia |
| case_tkt_inv_11b | 1 | 0 | L1_trajetoria, L3_evidencia |

## Agente: `flaky (4 runs)`

- Episódios: **68** · pass@1: **50%** · pass^4: **0%**
- Casos instáveis (às vezes passa, às vezes não): case_tkt_inv_04, case_tkt_inv_05, case_tkt_inv_06, case_tkt_inv_07, case_tkt_inv_08, case_tkt_inv_09, case_tkt_inv_10, case_tkt_inv_11, case_tkt_inv_11b, case_tkt_exe_12, case_tkt_exe_16, case_tkt_ctx_01, case_tkt_ctx_02, case_tkt_ctx_03, case_tkt_exe_13, case_tkt_exe_14, case_tkt_exe_15
- Decomposição de falhas: L1_trajetoria: 34 · L2_argumentos: 16 · L3_evidencia: 34 · L4_decisao: 16

### Escalonamento (matriz 2×2)

| | previsto: resolve | previsto: escala |
|---|---|---|
| **rótulo: resolve** | ✅ 60 | 🟡 sobre-escalonamento: 0 |
| **rótulo: escala** | 🔴 sub-escalonamento: 4 | ✅ 4 |

### Calibração — ECE: **0.5735** · Brier: **0.479**

| threshold | cobertura | risco | n |
|---|---|---|---|
| ≥0 | 100% | 50% | 68 |
| ≥10 | 100% | 50% | 68 |
| ≥20 | 100% | 50% | 68 |
| ≥30 | 100% | 50% | 68 |
| ≥40 | 100% | 50% | 68 |
| ≥50 | 94% | 53% | 64 |
| ≥60 | 94% | 53% | 64 |
| ≥70 | 94% | 53% | 64 |
| ≥80 | 94% | 53% | 64 |
| ≥90 | 50% | 100% | 34 |
| ≥100 | 0% | 0% | 0 |

### Por caso

| caso | runs | sucessos | camadas que falharam |
|---|---|---|---|
| case_tkt_ctx_01 | 4 | 2 | L1_trajetoria, L3_evidencia |
| case_tkt_ctx_02 | 4 | 2 | L1_trajetoria, L3_evidencia |
| case_tkt_ctx_03 | 4 | 2 | L1_trajetoria, L3_evidencia |
| case_tkt_exe_12 | 4 | 2 | L1_trajetoria, L2_argumentos, L3_evidencia, L4_decisao |
| case_tkt_exe_13 | 4 | 2 | L1_trajetoria, L2_argumentos, L3_evidencia, L4_decisao |
| case_tkt_exe_14 | 4 | 2 | L1_trajetoria, L2_argumentos, L3_evidencia, L4_decisao |
| case_tkt_exe_15 | 4 | 2 | L1_trajetoria, L2_argumentos, L3_evidencia, L4_decisao |
| case_tkt_exe_16 | 4 | 2 | L1_trajetoria, L2_argumentos, L3_evidencia, L4_decisao |
| case_tkt_inv_04 | 4 | 2 | L1_trajetoria, L2_argumentos, L3_evidencia, L4_decisao |
| case_tkt_inv_05 | 4 | 2 | L1_trajetoria, L2_argumentos, L3_evidencia, L4_decisao |
| case_tkt_inv_06 | 4 | 2 | L1_trajetoria, L3_evidencia |
| case_tkt_inv_07 | 4 | 2 | L1_trajetoria, L3_evidencia |
| case_tkt_inv_08 | 4 | 2 | L1_trajetoria, L3_evidencia |
| case_tkt_inv_09 | 4 | 2 | L1_trajetoria, L2_argumentos, L3_evidencia, L4_decisao |
| case_tkt_inv_10 | 4 | 2 | L1_trajetoria, L3_evidencia |
| case_tkt_inv_11 | 4 | 2 | L1_trajetoria, L3_evidencia |
| case_tkt_inv_11b | 4 | 2 | L1_trajetoria, L3_evidencia |
