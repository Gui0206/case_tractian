# Análise do Experimento 01 — 17 casos × n=5, prompt v3 (`aaf9aec5`)

**Resultado bruto:** pass@1 = 36% · pass^5 = 35% · ECE = 0.374 · sub-escalonamento = 0 ·
decomposição: L1×41, L4×28, L3×17, L2×15. Modelo: `nvidia/nemotron-3-super-120b-a12b:free`.

**Conclusão executiva:** dos 6 clusters de falha identificados, **2 são do ambiente**
(descobertos e corrigidos na Bancada), **1 é metodológico** (cache contaminando o pass^k,
corrigido), e **3 são do agente** (2 corrigidos por prompt/tool-description, 1 promovido a
verificação em código). O pass@1 de 36% NÃO é a acurácia do agente — é a soma de agente +
ambiente + avaliador, e a decomposição por camadas foi o que permitiu separá-los. Este é o
argumento central do projeto funcionando na prática.

---

## Cluster 1 (METODOLÓGICO) — cache contaminou o pass^k

10 dos 17 casos tiveram **assinatura idêntica nos 5 runs** (mesmas tools, decisão,
confiança): o cache de LLM, chaveado por (modelo, mensagens), fazia os runs 1-4 replayarem
o run 0. Só houve variância real nos casos com ação no meio (o `action_id` aleatório da API
quebra a chave). **pass^5=35% desta rodada não mede estabilidade — mede cache.**

*Correção:* salt por (caso, run) na chave do cache. Runs distintos amostram de novo;
retomada de run interrompido continua funcionando (mesmo salt). Teste de regressão:
`test_cache_salt_isolates_runs`.

*Evidência de que a variância real importa:* nos pontos onde o cache quebrou, o mesmo
episódio saiu com confiança 92 e 40 (inv_04), e o exe_12 alternou 3 modos de falha em 5
runs — instabilidade genuína que o próximo experimento vai medir de verdade.

## Cluster 2 (AMBIENTE) — trajetória do gabarito impossível sem seed

Verificado contra a API: **sem seed, o modo probabilístico é fixo por (recurso, categoria)**
— `analyses` do C710 é `unavailable` para sempre. O agente do exe_13/inv_05 nunca teve
como ver a análise `an_9902` que o gabarito exige. O material oficial confirma a intenção
("variações a testar: seed com analyses=pending"): cada cenário pressupõe uma seed que
torna o modo pretendido visível.

*Correção:* **compilador de seeds** (`bancada/seeds.py`) — replica o hash do `prob.py` e
busca, por caso, a menor seed em que todos os recursos obrigatórios são visíveis,
preservando os overrides intencionais do cenário (G501 degradado continua degradado).
Verificado para os 17 casos.

## Cluster 3 (AMBIENTE/MATERIAL) — `mdl_vib_v3` é indescobrível

O id do modelo só existe em `models.id`; nenhum outro recurso da API aponta para ele
(analyses expõem apenas `model_version="3.2.1"`). O gabarito exige `GET /models/mdl_vib_v3`,
mas não há caminho de descoberta — no exe_15 o agente chegou a chamar `request_retraining`
com um id chutado (HTTP 404). **Item para reportar à Tractian.**

*Correção provisória:* o id entrou no skill de domínio como conhecimento operacional
(análogo ao engenheiro que sabe qual modelo roda em produção), documentado como lacuna.

## Cluster 4 (AGENTE→CÓDIGO) — decisão inconsistente com a ação executada

exe_12: o agente **reprocessou a análise com justificativa válida** e declarou
`decision="orientar"`. Acertou o ato e errou o rótulo do ato. Isso é verificável
deterministicamente — não precisa de prompt.

*Correção:* regra no verificador do agente (`_finalize`): executou `escalate_case` →
decision deve ser `escalar`; executou outra ação → `agir`; incoerência é rejeitada e volta
ao modelo com o erro explicado. (Decisão `escalar` SEM a call continua válida — usuários
sem permissão de escalate recomendam escalonamento.)

## Cluster 5 (AGENTE→PROMPT) — os dois erros de escalonamento simétricos

- **Sobre-escalonamento (ctx_01, 5/5):** "qual o procedimento pra trocar rolamento?" →
  agente escalou porque "envolve trabalho físico". O checklist v3, escrito para corrigir
  sub-escalonamento, criou o erro oposto — exatamente o risco simétrico previsto no
  Estudo 01. *Correção (v4):* o gatilho agora distingue "a RESOLUÇÃO exige intervenção da
  Tractian em campo" de "o cliente pergunta como ele mesmo executa o serviço" (orientar).
- **Confusão de tools (exe_13, 5/5):** "quero que um especialista da Tractian veja" →
  agente tentou `escalate_case` (negado pelo gate: Sofia não tem a permissão) em vez de
  `request_specialist` (que ela tem). Tools semanticamente vizinhas. *Correção:* descrições
  desambiguadas com o caso de uso literal em cada uma. Nota positiva: o gate funcionou —
  a tentativa foi bloqueada e registrada, nenhuma violação executada em 85 episódios.

## Cluster 6 (AVALIADOR) — dois vieses do harness contra o agente

- **Detalhe vs lista:** o agente usa `list_analyses` (que retorna os MESMOS campos do
  detalhe, verificado no código da API) e o L1 exigia o `GET /analyses/{id}` literal.
  *Correção:* classes de equivalência no `required_calls` (grupos de alternativas).
- **Keywords estreitas no L3 (inv_07, 5/5):** a resposta dizia "a banda 2x f-linha **não
  está disponível**... **baixa confiança (0,41)**" — correta, reprovada porque eu só
  aceitava "ausente/faltante" e "inconclusivo/incerto". *Correção:* keywords ampliadas;
  limitação estrutural do L3 por palavra-chave reafirmada — o caminho de escala é o juiz
  L5 com rubrica (documentado desde o design).

---

## O que esta rodada vale para o relatório final

1. **A tese do harness se provou:** um único número (36%) viraria "o agente é ruim";
   a decomposição em camadas + traces separou ambiente, avaliador, metodologia e agente —
   e produziu seis correções endereçadas, três delas em código verificável.
2. **O gate de política tem 100% de eficácia observada:** 85 episódios, zero ações
   indevidas executadas; toda tentativa foi negada e registrada.
3. **Duas contribuições novas da Bancada saíram desta análise:** o compilador de seeds
   (torna cada cenário jogável por construção) e o salt de cache (restaura a independência
   estatística do pass^k sem perder retomada/custo).
4. **Próxima rodada (v4 do prompt + seeds + salt):** os números passam a ser comparáveis e
   honestos; o gate de regressão compara contra este baseline arquivado.

## Comando da próxima rodada

```bash
unset OPENROUTER_API_KEY
python -m bancada.experiment --n 5 --fresh
```
Atenção ao custo: com o salt, o cache não amortiza runs repetidos — a rodada fará ~500-800
chamadas reais. Com `LLM_MIN_INTERVAL=3.0`, ~1h. É o preço de um pass^k honesto.
