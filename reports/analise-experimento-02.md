# Análise do Experimento 02 — 17 casos × n=5, prompt v4 (`560f3e13`), runs independentes

**Resultado:** pass@1 = 55% · pass^5 = 35% · ECE = 0.279 · sub-escalonamento = 2 ·
decomposição: L1×29, L3×11, L4×8, L2×3. Modelo: `nvidia/nemotron-3-super-120b-a12b:free`.
Primeira rodada com pass^k estatisticamente honesto (salt de cache) e seeds compiladas.

## Evolução medida pelo harness (mesmos 17 casos, mesmo modelo)

| Rodada | Prompt/Bancada | pass@1 | pass^5 | ECE | L1 | L2 | L3 | L4 |
|---|---|---|---|---|---|---|---|---|
| Exp. 01 | v3 · sem seeds · cache contaminado | 36% | (35%)* | 0.374 | 41 | 15 | 17 | 28 |
| Exp. 02 | v4 · seeds + salt + equivalências | **55%** | **35%** | **0.279** | 29 | **3** | 11 | **8** |

\* pass^5 do Exp. 01 media replay de cache, não estabilidade — inválido por construção.

L2 (argumentos) caiu 15→3 e L4 (decisão) 28→8: o verificador decisão×ação em código e a
desambiguação de tools resolveram classes inteiras de erro. exe_13, que era 0/5 (confusão
escalate×specialist), foi a **5/5**. exe_14 e exe_16 estão 5/5 com confiança alta — ações
de impacto continuam 100% corretas quando executadas: **zero violações de política em 170
episódios acumulados**.

## O achado central: a confiança verbalizada é um sinal MORTO

Curva risco×cobertura desta rodada:

| Política simulada | Cobertura | Risco entre os atendidos |
|---|---|---|
| atende se conf ≥ 60 | 99% (84/85) | 45% |
| atende se conf ≥ 75 | 76% (65/85) | 49% |
| atende se conf ≥ 85 | 47% (40/85) | 50% |

**O risco não cai quando o threshold sobe.** Subir a régua de confiança joga fora metade
dos atendimentos sem reduzir a taxa de erro entre os que ficam — a confiança declarada não
discrimina acerto de erro (inv_11b: 0/5 com conf. média 89; ctx_03: 2/5 declarando 95;
inv_07: 4/5 declarando 65). Para ESTE modelo, uma política de escalonamento por threshold
de confiança é indistinguível de sorteio ponderado.

**Implicação direta para a hipótese central do projeto:** escalonamento confiável não pode
vir da autoavaliação do modelo; precisa vir de sinais verificáveis — gatilhos determinísticos
(status de envelope, permissões, tipo de caso) e/ou autoconsistência entre amostras. É a
política híbrida do design, agora com justificativa empírica própria, convergindo com a
literatura (AgentAbstain: capacidade não correlaciona com saber quando não agir).

## Anatomia do que resta (e a natureza de cada resto)

1. **L1 residual = lacunas específicas de roteiro, não mais ambiente** (todas determinísticas,
   0/5 ou quase): inv_10 nunca consulta `get_model` para comparar qualidade com requisitos;
   inv_11 consulta o modelo mas não o `learnable` do baseline; inv_11b não busca o
   procedimento de lubrificação; inv_05 ignora o `processing_state` do modelo (a causa raiz
   do cenário). *Correção v5:* roteiros expandidos com esses quatro gatilhos explícitos.
   A skill do `mdl_vib_v3` funcionou: exe_15 agora encontra e retreina o modelo certo.
2. **Instabilidade de decisão genuína** (o dado que o salt revelou): inv_04 escala em 3/5
   runs — o mesmo prompt, a mesma evidência, decisões opostas. exe_12 alterna três modos de
   falha em 5 runs. É o argumento empírico para pass^k como métrica de aceitação (um agente
   55%/35% não é "55% bom" — é imprevisível) e para autoconsistência como sinal de
   escalonamento.
3. **exe_15 (L3 5/5):** investigação e ação perfeitas; a resposta justifica o retreinamento
   por "baseline invalidado" sem comunicar o caráter RECORRENTE do erro (a dor do cliente:
   "nunca acerta"). Parte keywords estreitas (ampliadas), parte comunicação real do agente
   (instrução adicionada à política de ações).

## Limitações desta rodada

n=5 dá intervalos largos (3/5 vs 2/5 não é distinção estatística); um único modelo; L3 por
palavra-chave segue sendo aproximação do juiz L5; os rótulos binários de escalonamento
achatam gradações. O fluxo de melhoria contínua está demonstrado — o ganho marginal de mais
iterações de prompt é decrescente, e os próximos ganhos estruturais estão em: juiz L5,
autoconsistência como gatilho, e o experimento formal das 3 políticas de escalonamento
sobre estes mesmos traces.

## Estado para o relatório final

O projeto tem agora: 2 estudos formais (posição de instrução; iteração medida por gate),
2 experimentos completos com 170 episódios reais, 6 clusters de falha diagnosticados e
corrigidos com atribuição de causa (agente/ambiente/avaliador/método), 1 resultado
negativo publicável (confiança verbalizada = sinal morto → política híbrida), e o harness
que produziu tudo isso validado por discriminação. A narrativa da apresentação de 08/09
está completa; o que falta é empacotamento (gráficos, README final, demo).
