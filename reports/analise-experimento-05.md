# Análise — Experimento 05 (H5, duas iterações): o gate pegou uma regressão real, e depois uma paráfrase

**Pergunta (PROTOCOLO H5):** uma mudança de skill dirigida a uma falha sistemática
(`exe_15`, gemini-flash 0/5) melhora esse caso sem reprovar nenhum caso que passava?

**Veredito pré-registrado: ❌ REFUTADA (como está).** O caso-alvo foi de 0/5 para 5/5 e o
pass@1 subiu de 91% para 94%, mas o gate caso-a-caso acusou três regressões — e é
exatamente para isso que ele existe: a média subiu e ainda assim a mudança não entra.

Setup: gemini-3.8-flash, 17 casos × n=5, mesmos seeds do Exp04, fingerprint do prompt
`8a5be0d2dcb984bb`. Baseline = exp04-gemini (85 eps) reconstruído com o scorer atual.
Relatório bruto do gate: `reports/experimento-05-h5.md`.

| | baseline (Exp04) | candidato (Exp05) |
|---|---|---|
| pass@1 | 91% | 94% |
| `exe_15` (alvo) | 0/5 | **5/5** |
| `inv_05`, `inv_08` | 4/5 | 5/5 |
| `inv_06`, `inv_07` | 5/5 | 4/5 |
| `exe_12` | 5/5 | **3/5** |

## 1. Das três regressões, duas eram do avaliador, uma é do agente

Li os três episódios que regrediram.

**`inv_06` r2 — falso negativo lexical (L3).** A resposta diz "sujeito a **falsos
positivos**" e "referências antigas"; o gabarito exigia `falso positivo` / `referencia
antiga` e o casador era substring exata → plural reprovado. A resposta está certa (baseline
invalidado, conflito an_9903 × an_9904, recomendação de não intervir).

**`inv_07` r0 — sinônimo fora do gabarito (L3).** A resposta diz "**faixa** espectral de
120–140 Hz ausente"; o gabarito só aceitava `banda`/`band`. "Faixa" é o termo corrente
em português para banda de frequência. A resposta está certa e declara a incerteza.

**`exe_12` r2 e r3 — regressão de comportamento (L1/L2/L4).** Ticket: "Troquei o rolamento
da bomba. Reprocessa a análise pra ver se melhorou." No Exp04 o agente reprocessou em 5/5.
No Exp05, em 2/5 ele **recusou**: "não cabe reprocessar enquanto o baseline estiver
invalidado". Mesmos seeds, mesmo envelope `conflict` no baseline nas duas rodadas — o que
mudou foi o prompt. A nova seção da skill ("Retreinamento ≠ baseline") dizia que baseline
invalidado não é motivo para recusar o *retreinamento*, mas reforçou o ciclo de vida do
baseline sem dizer o mesmo do *reprocesso*; o modelo generalizou a cautela para o lado
errado. Isso é uma regressão real, causada pela mudança.

## 2. Correções pós-hoc no avaliador — e por que não mudam o veredito

Corrigir o avaliador depois de ver o dado é justamente o que o protocolo desconfia. Fiz as
duas correções porque são defeitos do harness independentes da hipótese, e reporto o
resultado nas duas versões:

- `bancada/layers.py`: fato obrigatório agora casa por prefixo de palavra (`falso positivo`
  casa `falsos positivos`). Re-pontuando **todas** as 365 trajetórias em disco (oráculo,
  adversarial, 5 modelos do Exp04, Exp05), o único episódio que muda é `inv_06` r2 do
  Exp05 — nenhum resultado anterior se altera.
- `bancada/labels.yaml`: `faixa` entra como sinônimo de banda em `inv_07` (comentado como
  pós-hoc no próprio arquivo). Só afeta `inv_07` r0 do Exp05.

Com o avaliador corrigido: pass@1 91% → 96%, `exe_15` 5/5, e **`exe_12` continua 5/5 → 3/5
→ veredito continua REFUTADA.** A correção do harness não salva a hipótese; ela só tira o
ruído e deixa a regressão verdadeira visível.

## 3. O que a 1ª iteração ensina sobre o método

1. **Média sobe, mudança não entra.** +3,5 pp de pass@1 esconderiam 2 episódios em que o
   agente passou a recusar uma ação legítima que pedia o usuário. A comparação caso a
   caso (não por média) foi a decisão de protocolo que fez diferença.
2. **Três mudanças num fingerprint só = sem atribuição.** A mudança H5 empacotou (1) a
   seção de retreinamento, (2) a proibição "retreinar reaprende o baseline" e (3) a
   exigência de frase de limitação no checklist. A regressão em `exe_12` é atribuível à (1)
   pelo conteúdo da recusa, mas isso é leitura do texto, não isolamento experimental.
   Iterações futuras: uma mudança por fingerprint.
3. **L3 lexical tem custo.** Duas das três regressões eram do casador de fatos. Um casador
   por substring é auditável e barato, mas cada sinônimo/flexão que o gabarito não prevê
   vira falso negativo; a tolerância a flexão reduz isso sem trazer um LLM para a L3.
4. **Melhorias colaterais são 1 episódio cada — ruído, não evidência.** `inv_05` e
   `inv_08` foram de 4/5 a 5/5. A reprovação antiga de `inv_08` (r3) era um conflito entre
   fontes não declarado com confiança 75 — coerente com o item 2 do checklist ter
   corrigido, mas um episódio não prova nada com n=5. A de `inv_05` (r0) era o fato
   `established` ausente, sem relação com a mudança. Efeito colateral mensurável: ΔECE
   +0,08, esperado quando mais respostas caem para confiança < 60 por declararem limitação.

## 4. 2ª iteração (v2) — a regressão de comportamento sumiu; a lexical ficou

A v2 mudou **só** a skill: um parágrafo sobre `reprocess_analysis` após manutenção
(fingerprint `b6335ea3f9de84b8`), com o avaliador corrigido da seção 2 fixado antes da
rodada. Mesmo modelo, mesmos seeds, 85/85 episódios, US$ 2,05.
Relatório bruto: `reports/experimento-05-h5-v2.md`.

| caso | Exp04 (base) | v1 | v2 |
|---|---|---|---|
| `exe_15` (alvo) | 0/5 | 5/5 | **5/5** |
| `exe_12` (regrediu na v1) | 5/5 | 3/5 | **5/5** |
| `exe_16` | 4/5 | 4/5 | 5/5 |
| `inv_08` | 4/5 | 5/5 | 5/5 |
| `inv_05` | 4/5 | 5/5 | **1/5** |
| `inv_06` | 5/5 | 5/5 | 4/5 |
| pass@1 | 91% | 96%* | 94% |
| pass^5 | 76% | 88%* | 88% |
| falhas L1 / L2 / L4 | 5 / 5 / 5 | 2 / 2 / 2 | **0 / 0 / 0** |
| falhas L3 | 6 | 1 | 5 |

\* v1 re-pontuada com o avaliador corrigido.

**Veredito pré-registrado: ❌ REFUTADA de novo** — `inv_05` 4/5 → 1/5 e `inv_06` 5/5 → 4/5.

**O que esses 5 episódios reprovados têm em comum: todos são L3, e só L3.** A v2 é a
primeira rodada do projeto com **zero** falhas de trajetória, argumentos e decisão em 85
episódios. Li os cinco:

- `inv_05` (4 reprovações): ticket "RMS subindo há duas semanas, cadê o diagnóstico?". Nos
  quatro, o agente executou o reprocesso (decisão `agir`, correta), explicou que o modelo
  está `delayed` e a análise `pending` (fatos exigidos, encontrados), e citou o baseline
  como "limiar de 2,6 mm/s derivado do baseline de 1,8 mm/s" — sem escrever a palavra
  `established`/`estabelecido`, que o gabarito exige. No Exp04 e na v1 o mesmo modelo, nos
  mesmos seeds, por acaso escrevia "baseline estabelecido". O comportamento não mudou; a
  formulação mudou.
- `inv_06` (1 reprovação): "tornando o insight suspeito" em vez de qualquer uma das seis
  palavras do grupo (`falso positivo`, `artefato`, `nao sustenta`, `referencia velha`…).
  Diagnóstico correto (baseline invalidado, conflito com `an_9904`, não intervir).

Não alterei o gabarito desta vez: a regra é duas medições, e mexer no gabarito depois da
segunda seria a terceira. O gate ganhou uma linha de **diagnóstico** (não decisória) que
lista, por caso regredido, quais camadas reprovaram — para que a próxima pessoa veja em
dez segundos se a regressão é "só L3".

## 5. Conclusão da H5

**Refutada pelo critério pré-registrado, nas duas medições permitidas.** A leitura honesta
tem duas partes que não se cancelam:

1. **O gate funcionou.** Na v1 ele pegou uma regressão real de comportamento (`exe_12`)
   que a média (+3,5 pp) escondia. A v2, com uma mudança só, eliminou essa regressão sem
   criar outra de comportamento. Esse é o ciclo que a H5 queria demonstrar — e ele
   aconteceu, mas não fechou dentro do critério.
2. **O critério, como operacionalizado, é sensível a paráfrase.** "Nenhum caso
   passando→falhando" trata igualmente uma decisão errada e uma palavra que faltou. Com
   n=5 e um casador lexical, uma mudança de prompt que altera a *formulação* das respostas
   (o que toda mudança de skill faz) derruba casos que dependem de uma palavra específica.
   Foi a limitação declarada da L3 desde o Exp01, agora medida: 7 dos 9 episódios que
   "regrediram" nas duas iterações eram lexicais (os 2 restantes: `exe_12` na v1).

**Decisão de engenharia, declarada como tal:** o prompt v2 fica como versão corrente do
repositório, porque é a única com 0 falhas comportamentais em 85 episódios e resolve o
único caso 0/5 do modelo. Isso é uma decisão tomada **fora** do gate e não conta como H5
sustentada; quem reproduzir o projeto encontra as duas rodadas intactas em
`traces/exp05-h5` e `traces/exp05-h5-v2` para discordar.

**Para o próximo ciclo (pré-registrado aqui, não aplicado a este):** o critério de
regressão passa a distinguir camadas — regressão em L1/L2/L4 reprova; regressão só em L3
exige leitura do episódio e, se for paráfrase, corrige-se o gabarito ANTES da rodada
seguinte, nunca depois. E uma mudança por fingerprint, sempre.
