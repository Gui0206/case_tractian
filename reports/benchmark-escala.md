# Benchmark de escala do harness

**Pergunta:** a Bancada aguenta volume? (runner, gate, camadas, pass^k, calibração)

**Método:** oracle scriptado (sem LLM — mede SÓ a máquina do harness) contra a API real
local, episódios completos de ponta a ponta (loop + gate + scoring + agregação).

| Configuração | Episódios | Tempo | Throughput |
|---|---|---|---|
| Sequencial | 85 | 6.6s | 12.9 ep/s |
| Paralelo (12 workers) | **1020** | 58.6s | 17.4 ep/s |

Na rodada de 1020 episódios: pass@1 100%, pass^60 100% (oracle), matriz 2×2
correta (900 atendidos-certos, 120 escalados-certos, 0 erros) — as métricas escalam
intactas. **Gargalos honestos:** (1) a API local roda em 1 worker uvicorn — o teto de
~17 ep/s é dela, não do harness; (2) com LLM real, o teto é o rate limit do provedor
(o throttle agora é GLOBAL por endpoint, então N workers respeitam o mesmo limite —
paralelismo ajuda quando o provedor permite mais requisições, ex.: chave paga).

Implicação: avaliar 500 casos × 5 runs (2.500 episódios) é ~3 min de harness; o custo
real é 100% do lado do LLM — exatamente onde deve estar.
