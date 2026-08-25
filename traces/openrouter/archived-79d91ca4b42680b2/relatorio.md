# Bancada — nvidia/nemotron-3-super-120b-a12b:free

## Agente: `nvidia/nemotron-3-super-120b-a12b:free`

- Episódios: **2** · pass@1: **0%**
- Casos instáveis (às vezes passa, às vezes não): nenhum
- Decomposição de falhas: L1_trajetoria: 2 · L2_argumentos: 1 · L3_evidencia: 1 · L4_decisao: 1

### Escalonamento (matriz 2×2)

| | previsto: resolve | previsto: escala |
|---|---|---|
| **rótulo: resolve** | ✅ 1 | 🟡 sobre-escalonamento: 0 |
| **rótulo: escala** | 🔴 sub-escalonamento: 1 | ✅ 0 |

### Calibração — ECE: **0.75** · Brier: **0.565**

| threshold | cobertura | risco | n |
|---|---|---|---|
| ≥0 | 100% | 100% | 2 |
| ≥10 | 100% | 100% | 2 |
| ≥20 | 100% | 100% | 2 |
| ≥30 | 100% | 100% | 2 |
| ≥40 | 100% | 100% | 2 |
| ≥50 | 100% | 100% | 2 |
| ≥60 | 100% | 100% | 2 |
| ≥70 | 100% | 100% | 2 |
| ≥80 | 50% | 100% | 1 |
| ≥90 | 0% | 0% | 0 |
| ≥100 | 0% | 0% | 0 |

### Por caso

| caso | runs | sucessos | camadas que falharam |
|---|---|---|---|
| case_tkt_ctx_02 | 1 | 0 | L1_trajetoria, L3_evidencia |
| case_tkt_inv_04 | 1 | 0 | L1_trajetoria, L2_argumentos, L4_decisao |
