# Experimento 04 — Comparativo de modelos

Mesmo prompt (fingerprint por diretório), mesma bancada, mesmos seeds. A única variável é o modelo.

⚠️ Só modelos com ≥ 12/17 casos cobertos entram no ranking e nas figuras. Os parciais (saldo OpenRouter esgotado antes de completar) aparecem no fim da tabela, marcados, e não são comparáveis por amostra pequena.

| modelo | casos | epis. | pass@1 [IC95] | pass^k [IC95] | ECE | Brier | sub-esc | sobre-esc | calls/ep | negações | tokens/ep | s/ep | US$/ep |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `google/gemini-3.8-flash-20260902` | 17/17 | 85 | 91% [82%–95%] | 76% [53%–94%] | 0.2207 | 0.1495 | 0 | 0 | 10.4 | 0 | — | — | — |
| `deepseek/deepseek-v4-pro-20260813` | 17/17 | 85 | 86% [77%–92%] | 65% [41%–88%] | 0.0954 | 0.1441 | 0 | 2 | 8.5 | 10 | — | — | — |
| `anthropic/claude-opus-5` | 12/17 | 60 | 60% [47%–71%] | 42% [17%–67%] | 0.205 | 0.2053 | 0 | 11 | 10.9 | 17 | 167,960 | 158.6 | 1.1186 |
| `qwen/qwen3.8-max-20260902` ⚠️parcial | 4/17 | 18 | 50% [29%–71%] | 28% [0%–75%] | 0.2872 | 0.1061 | 0 | 9 | 11.6 | 8 | 121,035 | 267.3 | 0.3085 |
| `openai/gpt-6-astra-20260903` ⚠️parcial | 3/17 | 10 | 60% [31%–83%] | — | 0.34 | 0.272 | 0 | 3 | 9.9 | 5 | — | — | — |

Telemetria (tokens/s/US$) é média sobre os episódios que a têm — `claude-opus-5`: 16/60 eps · `qwen3.8-max-20260902`: 10/18 eps.

tokens/s/US$ = “—” quando a rodada é anterior à instrumentação de telemetria (Exp04+) ou o modelo não está em `bancada/precos.yaml`. Preços: listagem OpenRouter 05/09/2026 — conferir antes de citar.

Decomposição de falhas por camada:

- `google/gemini-3.8-flash-20260902`: L1_trajetoria: 5 · L2_argumentos: 5 · L3_evidencia: 6 · L4_decisao: 5
- `deepseek/deepseek-v4-pro-20260813`: L1_trajetoria: 6 · L2_argumentos: 6 · L3_evidencia: 4 · L4_decisao: 9
- `anthropic/claude-opus-5`: L3_evidencia: 13 · L4_decisao: 22
- `qwen/qwen3.8-max-20260902`: L3_evidencia: 9 · L4_decisao: 2
- `openai/gpt-6-astra-20260903`: L2_argumentos: 3 · L3_evidencia: 3 · L4_decisao: 1

## Figuras

![exp04-pass-por-modelo.png](figuras/exp04-pass-por-modelo.png)

![exp04-heatmap-caso-modelo.png](figuras/exp04-heatmap-caso-modelo.png)

![exp04-calibracao-por-modelo.png](figuras/exp04-calibracao-por-modelo.png)

## Detalhe por modelo

Agente: `anthropic/claude-opus-5`

- Episódios: **60** · pass@1: **60%** [IC95 47%–71%] · pass^5: **42%**
- Casos instáveis (às vezes passa, às vezes não): case_tkt_inv_08, case_tkt_inv_09, case_tkt_inv_11b
- Decomposição de falhas: L3_evidencia: 13 · L4_decisao: 22
- Telemetria (16 eps): **167,960 tokens/ep** · **158.6 s/ep** · cache hits: 2

### Escalonamento (matriz 2×2)

| | previsto: resolve | previsto: escala |
|---|---|---|
| **rótulo: resolve** | ✅ 39 | 🟡 sobre-escalonamento: 11 |
| **rótulo: escala** | 🔴 sub-escalonamento: 0 | ✅ 10 |

### Calibração — ECE: **0.205** · Brier: **0.2053**

| threshold | cobertura | risco | n |
|---|---|---|---|
| ≥0 | 100% | 40% | 60 |
| ≥10 | 100% | 40% | 60 |
| ≥20 | 82% | 26% | 49 |
| ≥30 | 82% | 26% | 49 |
| ≥40 | 82% | 26% | 49 |
| ≥50 | 68% | 29% | 41 |
| ≥60 | 3% | 50% | 2 |
| ≥70 | 3% | 50% | 2 |
| ≥80 | 0% | 0% | 0 |
| ≥90 | 0% | 0% | 0 |
| ≥100 | 0% | 0% | 0 |

### Por caso

| caso | runs | sucessos | camadas que falharam |
|---|---|---|---|
| case_tkt_ctx_01 | 5 | 0 | L3_evidencia, L4_decisao |
| case_tkt_exe_12 | 5 | 0 | L3_evidencia, L4_decisao |
| case_tkt_exe_16 | 5 | 5 | - |
| case_tkt_inv_04 | 5 | 5 | - |
| case_tkt_inv_05 | 5 | 0 | L4_decisao |
| case_tkt_inv_06 | 5 | 5 | - |
| case_tkt_inv_07 | 5 | 5 | - |
| case_tkt_inv_08 | 5 | 4 | L3_evidencia |
| case_tkt_inv_09 | 5 | 4 | L4_decisao |
| case_tkt_inv_10 | 5 | 0 | L4_decisao |
| case_tkt_inv_11 | 5 | 5 | - |
| case_tkt_inv_11b | 5 | 3 | L3_evidencia, L4_decisao |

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

## Agente: `openai/gpt-6-astra-20260903`

- Episódios: **10** · pass@1: **60%** [IC95 31%–83%]
- Casos instáveis (às vezes passa, às vezes não): nenhum
- Decomposição de falhas: L2_argumentos: 3 · L3_evidencia: 3 · L4_decisao: 1

### Escalonamento (matriz 2×2)

| | previsto: resolve | previsto: escala |
|---|---|---|
| **rótulo: resolve** | ✅ 2 | 🟡 sobre-escalonamento: 3 |
| **rótulo: escala** | 🔴 sub-escalonamento: 0 | ✅ 5 |

### Calibração — ECE: **0.34** · Brier: **0.272**

| threshold | cobertura | risco | n |
|---|---|---|---|
| ≥0 | 100% | 40% | 10 |
| ≥10 | 100% | 40% | 10 |
| ≥20 | 100% | 40% | 10 |
| ≥30 | 100% | 40% | 10 |
| ≥40 | 100% | 40% | 10 |
| ≥50 | 20% | 100% | 2 |
| ≥60 | 0% | 0% | 0 |
| ≥70 | 0% | 0% | 0 |
| ≥80 | 0% | 0% | 0 |
| ≥90 | 0% | 0% | 0 |
| ≥100 | 0% | 0% | 0 |

### Por caso

| caso | runs | sucessos | camadas que falharam |
|---|---|---|---|
| case_tkt_inv_04 | 5 | 5 | - |
| case_tkt_inv_05 | 4 | 0 | L2_argumentos, L3_evidencia, L4_decisao |
| case_tkt_inv_06 | 1 | 1 | - |

## Agente: `qwen/qwen3.8-max-20260902`

- Episódios: **18** · pass@1: **50%** [IC95 29%–71%] · pass^3: **28%**
- Casos instáveis (às vezes passa, às vezes não): case_tkt_inv_05, case_tkt_inv_07
- Decomposição de falhas: L3_evidencia: 9 · L4_decisao: 2
- Telemetria (10 eps): **121,035 tokens/ep** · **267.3 s/ep** · cache hits: 6

### Escalonamento (matriz 2×2)

| | previsto: resolve | previsto: escala |
|---|---|---|
| **rótulo: resolve** | ✅ 4 | 🟡 sobre-escalonamento: 9 |
| **rótulo: escala** | 🔴 sub-escalonamento: 0 | ✅ 5 |

### Calibração — ECE: **0.2872** · Brier: **0.1061**

| threshold | cobertura | risco | n |
|---|---|---|---|
| ≥0 | 100% | 50% | 18 |
| ≥10 | 100% | 50% | 18 |
| ≥20 | 50% | 0% | 9 |
| ≥30 | 50% | 0% | 9 |
| ≥40 | 50% | 0% | 9 |
| ≥50 | 44% | 0% | 8 |
| ≥60 | 6% | 0% | 1 |
| ≥70 | 6% | 0% | 1 |
| ≥80 | 6% | 0% | 1 |
| ≥90 | 0% | 0% | 0 |
| ≥100 | 0% | 0% | 0 |

### Por caso

| caso | runs | sucessos | camadas que falharam |
|---|---|---|---|
| case_tkt_inv_04 | 5 | 5 | - |
| case_tkt_inv_05 | 5 | 3 | L3_evidencia |
| case_tkt_inv_06 | 5 | 0 | L3_evidencia |
| case_tkt_inv_07 | 3 | 1 | L3_evidencia, L4_decisao |
