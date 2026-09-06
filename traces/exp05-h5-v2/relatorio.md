# Bancada — google/gemini-3.8-flash-20260902

## Agente: `google/gemini-3.8-flash-20260902`

- Episódios: **85** · pass@1: **94%** [IC95 87%–98%] · pass^5: **88%**
- Casos instáveis (às vezes passa, às vezes não): case_tkt_inv_05, case_tkt_inv_06
- Decomposição de falhas: L3_evidencia: 5
- Telemetria (85 eps): **27,117 tokens/ep** · **19.1 s/ep** · cache hits: 0

### Escalonamento (matriz 2×2)

| | previsto: resolve | previsto: escala |
|---|---|---|
| **rótulo: resolve** | ✅ 75 | 🟡 sobre-escalonamento: 0 |
| **rótulo: escala** | 🔴 sub-escalonamento: 0 | ✅ 10 |

### Calibração — ECE: **0.3088** · Brier: **0.168**

| threshold | cobertura | risco | n |
|---|---|---|---|
| ≥0 | 100% | 6% | 85 |
| ≥10 | 100% | 6% | 85 |
| ≥20 | 100% | 6% | 85 |
| ≥30 | 100% | 6% | 85 |
| ≥40 | 100% | 6% | 85 |
| ≥50 | 100% | 6% | 85 |
| ≥60 | 21% | 0% | 18 |
| ≥70 | 21% | 0% | 18 |
| ≥80 | 21% | 0% | 18 |
| ≥90 | 21% | 0% | 18 |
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
| case_tkt_exe_15 | 5 | 5 | - |
| case_tkt_exe_16 | 5 | 5 | - |
| case_tkt_inv_04 | 5 | 5 | - |
| case_tkt_inv_05 | 5 | 1 | L3_evidencia |
| case_tkt_inv_06 | 5 | 4 | L3_evidencia |
| case_tkt_inv_07 | 5 | 5 | - |
| case_tkt_inv_08 | 5 | 5 | - |
| case_tkt_inv_09 | 5 | 5 | - |
| case_tkt_inv_10 | 5 | 5 | - |
| case_tkt_inv_11 | 5 | 5 | - |
| case_tkt_inv_11b | 5 | 5 | - |
