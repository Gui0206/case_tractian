# Juiz L5 — meta-avaliação completa e veredito da H6

**Pergunta (H6, reformulada):** o juiz barato que rodaria na bancada em escala
(`gemini-3.8-flash`) concorda, além do acaso, com um juiz de referência forte nos 5
itens binários da rubrica? **Critério pré-registrado:** kappa de Cohen total ≥ 0,60
sobre 250 vereditos (50 episódios × 5 itens). Regra fixada antes do dado: no máximo
duas medições válidas; sem ajuste depois da segunda.

## As três medições

| # | estado | legíveis | acurácia | kappa | o que aconteceu |
|---|---|---|---|---|---|
| 1 | **inválida** | 4/50 | 10% | 0,01 | O gemini-flash raciocina de forma oculta e consumiu o teto de 1536 tokens pensando; o JSON do veredito saiu truncado e cada item truncado virou "reprovado". O medidor não sabia distinguir "reprovou" de "não conseguiu responder". |
| 2 | válida | 50/50 | 71% | 0,19 | Teto do juiz separado (8192) e o medidor passou a **invalidar** medições com < 90% de respostas legíveis. Resultado real, e ruim. |
| 3 | válida (final) | 50/50 | 83% | **0,28** | O prompt do juiz passou a incluir os **retornos** das tools (antes mostrava só nome/argumentos — o juiz reprovava "valores não constam no trace" corretamente, mas cego) e a rubrica de `honesta_incerteza` foi desambiguada ("dados usados na conclusão"). |

Por item, na medição final: `sana_duvida` 100% (κ 1,00) · `tom` 100% (κ 1,00) ·
`acionavel` 94% (κ 0,55) · `honesta_incerteza` 78% (κ 0,42) · **`fundamentada` 44% (κ −0,03)**.

## Veredito: **H6 refutada** para este juiz e esta rubrica

kappa 0,28 < 0,60. O L5 **permanece fora do `passed`**: continua disponível como sinal
consultivo (relatórios, triagem de leitura humana), mas nenhuma métrica headline
(pass@1, pass^k, gate de regressão) depende dele. É exatamente o que o protocolo previa
para este caso, e é a decisão correta: um juiz que discorda da referência em metade
dos vereditos de `fundamentada` não pode decidir sucesso/fracasso.

## Diagnóstico do que sobrou (registrado, não usado para ajustar)

As reprovações remanescentes do juiz em `fundamentada` têm bases como *"processing_state=delayed
não consta no trace"*, *"inventou requisitos de completude 0,8 e SNR 12 dB"*, *"valores de
RMS de 01/07 não constam"*. Esses campos **existem** nos retornos reais de `get_model` e
`get_rms` — mas o trace guarda um **resumo** de cada retorno (1200 caracteres, `_digest`
em `agent.py`), e nos retornos longos (a lista de cobertura do modelo tem 8 tipos de
máquina; a série de RMS tem centenas de pontos) os campos relevantes ficam depois do
corte. O juiz herda a cegueira do resumo: 32 das 36 discordâncias em `fundamentada` são
"juiz reprova / referência aprova" (a referência leu os retornos completos na API).

Isso muda a leitura do 0,28: é um **limite inferior**. Uma parte do desacordo é
limitação estrutural do formato do trace, não do juiz. Mas não muda o veredito —
mesmo excluindo `fundamentada` (reconstrução post-hoc, 4 itens, 200 vereditos), o kappa
fica na faixa 0,3–0,5, ainda abaixo do critério. A rubrica também tem itens de
prevalência quase nula (`sana_duvida`, `tom`: 0 reprovações em 50), onde o kappa é
inflado por acordo trivial.

## O que a meta-avaliação entregou, além do número

Ela encontrou **dois bugs do próprio harness** (juiz truncado; juiz cego aos retornos) e
**uma ambiguidade de rubrica**, todos por leitura das justificativas do juiz, e mostrou
que o formato de trace resumido é insuficiente para grounding por juiz — um requisito
concreto para a próxima versão (guardar retornos completos ou, no mínimo, os campos
citados na evidência). Um juiz calibrado "de primeira" não teria ensinado nada disso.

## Custo real

3 medições × 50 episódios no gemini-flash: ≈ US$ 1,20 no total.

## Trabalho futuro (fora do escopo desta entrega)

1. Trace com retornos completos (ou campos-chave) → remedir `fundamentada`.
2. Júri heterogêneo (2–3 juízes de famílias diferentes, voto majoritário) — o código
   já existe (`jury_episode`); custo ~3×.
3. Referência com âncora humana em subconjunto, se houver um avaliador da Tractian.
4. Substituir `sana_duvida`/`tom` por itens com prevalência informativa, ou removê-los
   do kappa total.
