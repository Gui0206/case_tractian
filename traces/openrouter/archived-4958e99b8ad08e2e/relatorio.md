# Bancada — nvidia/nemotron-3-super-120b-a12b:free

## Agente: `nvidia/nemotron-3-super-120b-a12b:free`

- Episódios: **2** · pass@1: **50%**
- Casos instáveis (às vezes passa, às vezes não): nenhum
- Decomposição de falhas: L1_trajetoria: 1 · L2_argumentos: 1 · L4_decisao: 1

### Escalonamento (matriz 2×2)

| | previsto: resolve | previsto: escala |
|---|---|---|
| **rótulo: resolve** | ✅ 1 | 🟡 sobre-escalonamento: 0 |
| **rótulo: escala** | 🔴 sub-escalonamento: 1 | ✅ 0 |

### Calibração — ECE: **0.475** · Brier: **0.3662**

| threshold | cobertura | risco | n |
|---|---|---|---|
| ≥0 | 100% | 50% | 2 |
| ≥10 | 100% | 50% | 2 |
| ≥20 | 100% | 50% | 2 |
| ≥30 | 100% | 50% | 2 |
| ≥40 | 100% | 50% | 2 |
| ≥50 | 100% | 50% | 2 |
| ≥60 | 100% | 50% | 2 |
| ≥70 | 100% | 50% | 2 |
| ≥80 | 100% | 50% | 2 |
| ≥90 | 50% | 0% | 1 |
| ≥100 | 0% | 0% | 0 |

### Por caso

| caso | runs | sucessos | camadas que falharam |
|---|---|---|---|
| case_tkt_ctx_02 | 1 | 1 | - |
| case_tkt_inv_04 | 1 | 0 | L1_trajetoria, L2_argumentos, L4_decisao |
