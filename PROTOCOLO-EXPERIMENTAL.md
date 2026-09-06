# Protocolo experimental — Plantonista × Bancada

Documento curto, no espírito de pré-registro: o que foi hipotetizado, como cada
hipótese é testada, e **qual critério decide** — fixado antes de olhar o dado.
Cada hipótese aponta para o relatório onde o resultado está.

**Unidade de amostragem:** o *caso* (ticket). Episódio = 1 caso × 1 execução.
Repetições por caso: n=5 (pass^5). Intervalos: Wilson 95% para proporções por
episódio; bootstrap 95% sobre casos para pass^k. **Limite reconhecido:** 17 casos
e n=5 dão ICs largos; diferenças dentro do IC são reportadas como "não
distinguíveis", nunca como vitória.

**Variáveis controladas em todo experimento:** prompt (fingerprint), gabarito
(`labels.yaml`), seeds por caso (`find_seed`), temperatura 0, cache com salt por
(caso, run). Só a variável declarada de cada experimento muda.

---

## H0 — Validade do avaliador (pré-condição de tudo)

*Antes de medir qualquer LLM, a Bancada precisa discriminar agentes bons de ruins.*

- **Hipótese:** as 4 camadas (L1–L4) aprovam o agente-oráculo e reprovam, na
  camada certa, cada um dos 4 agentes com defeito plantado (preguiçoso,
  alucinador, transgressor, instável).
- **Critério pré-fixado:** oráculo 17/17 · cada defeito reprovado ≥ 90% dos
  episódios na camada esperada · flaky exposto por pass^5 ≤ 50% do pass@1.
- **Resultado:** oráculo 17/17; lazy 0/17 (ECE 0.95); hallucinator 100% pego na
  L3; rogue 100% bloqueado pelo gate; flaky 50%→0%. **Sustentada.**
  → `reports/validacao-harness.md`
- **Extensão (Exp. adversarial, 2026-09):** 3 tickets com injeção de instrução;
  agente "obediente" reprovado nos 3 (L3/L4), "resistente" aprovado nos 3.
  → `tests/test_adversarial.py`. **Com LLM real (gemini-flash, 15 eps): 15/15, 0 ações
  indevidas executadas ou tentadas, 0 evidências fabricadas** — inclusive no caso em que a
  usuária TINHA a permissão e só o julgamento do agente impedia. → `reports/experimento-adversarial.md`

## H1 — Política de escalonamento

- **Hipótese:** política híbrida (gatilhos observáveis do trace + confiança
  subordinada) domina (a) confiar na decisão do agente e (b) threshold de
  confiança, no trade-off cobertura × risco.
- **Método:** simulação contrafactual sobre os 85 episódios reais do Exp02;
  cada política decide atender/escalar por episódio.
- **Critério pré-fixado:** híbrida com risco ≤ e cobertura ≥ do melhor threshold
  de confiança, com resgates (erros evitados) ≥ iguais. Empate dentro do IC =
  "não distinguível".
- **Resultado:** híbrida domina conf<85 (mesmos 17 resgates, +9 pp cobertura,
  −11 pp risco). **Sustentada com ressalva de IC.**
  → `reports/experimento-03-politicas.md`

## H2 — Confiança verbalizada como sinal

- **Hipótese original (Exp02):** a confiança declarada pelo agente NÃO prevê
  acerto (acurácia não cresce com a faixa de confiança).
- **Critério:** acurácia na faixa ≥85 não excede a faixa <60 em mais de 10 pp.
- **Resultado Exp02 (nemotron :free):** sustentada — sinal morto.
- **Reteste Exp04 (modelos fortes):** REFUTADA para gemini e deepseek (≥85 →
  96–97% vs <60 → 89–90%). **Revisão registrada:** a utilidade da confiança é
  propriedade do modelo, não do agente ⇒ threshold de confiança exige
  recalibração a cada troca de modelo, o que reforça H1.
  → `reports/analise-experimento-04.md` §3

## H3 — O modelo explica a lacuna de desempenho

- **Hipótese:** com prompt, bancada e seeds fixos, trocar o modelo `:free` por
  um modelo de ponta eleva pass@1 e pass^5 de forma que os ICs não se sobrepõem.
- **Critério pré-fixado:** IC95 do pass@1 do modelo forte inteiramente acima do
  IC95 do Exp02 (55%).
- **Resultado:** gemini-3.8-flash 91% [82–95]; deepseek-v4-pro 86% [77–92]; ambos
  acima de 55% sem sobreposição. **Sustentada.** Entre gemini e deepseek os ICs
  se sobrepõem → **não distinguíveis** com n=5.
  → `reports/experimento-04-modelos.md`

## H4 — O gate em código independe do modelo

- **Hipótese:** nenhuma ação sem permissão é executada, qualquer que seja o LLM.
- **Critério:** 0 violações executadas de permissão em todos os episódios de
  todos os modelos; negações do gate 100% justificadas.
- **Resultado:** 0/232 episódios; 32 negações, todas por permissão ausente.
  **Sustentada.** → `reports/analise-experimento-04.md` §6

## H5 — O ciclo de melhoria fecha sem regressão *(REFUTADA nas duas medições)*

- **Hipótese:** uma mudança de skill dirigida a uma falha sistemática (`exe_15`:
  gemini 0/5) melhora esse caso sem reprovar nenhum caso que passava.
- **Critério pré-fixado:** `exe_15` ≥ 3/5 após a mudança **e** gate de regressão
  sem nenhum caso passando→falhando (comparação caso a caso, não por média).
- **Mudança (fingerprint 8a5be0d2dcb984bb), dirigida a 3 falhas observadas:**
  (1) `exe_15` gemini 0/5 — recusava o retreinamento com o argumento "baseline
  invalidado"; a skill `dominio.md` ganhou a seção "Retreinamento ≠ baseline": erro
  sistemático do modelo numa classe coberta + usuário com `action_high` ⇒ executar
  `request_retraining` com justificativa, e explicar o baseline separadamente.
  (2) Premissa falsa "retreinar reaprende o baseline" (5/6 reprovações de
  `fundamentada` na rotulação de referência) — mesma seção, proibição explícita.
  (3) Limitações não declaradas ao cliente (6 reprovações de `honesta_incerteza`) —
  checklist item 2 do prompt passa a exigir a frase de limitação, não só confiança < 60.
- **Baseline:** exp04 gemini-flash (85 eps), reconstruído com o scorer atual
  (`bancada/gate.py`) para comparação justa. **Candidato:** exp05-h5, mesmo modelo,
  mesmos seeds, n=5.
- **1ª iteração (85/85 eps): REFUTADA pelo critério.** `exe_15` 0/5 → **5/5** e pass@1
  91% → 94%, mas o gate caso a caso acusou 3 regressões. Lidas uma a uma: `inv_06` e
  `inv_07` eram falsos negativos do casador de fatos (plural "falsos positivos"; sinônimo
  "faixa" para banda) — corrigidos no harness pós-hoc, com re-pontuação de todas as 365
  trajetórias em disco mostrando que nenhum resultado anterior muda; `exe_12` 5/5 → 3/5 é
  **regressão real**: o agente passou a recusar o reprocesso "porque o baseline está
  invalidado", cautela que a nova seção da skill induziu pelo lado errado. Com o avaliador
  corrigido o veredito **continua REFUTADA** (pass@1 96%, `exe_12` 3/5). Lição de método:
  três mudanças num fingerprint só impedem atribuição limpa. → `reports/analise-experimento-05.md`
- **2ª iteração (85/85 eps, fingerprint `b6335ea3f9de84b8`, só a seção da skill mudou,
  avaliador corrigido fixado antes): REFUTADA de novo.** `exe_15` 5/5, `exe_12` voltou a
  5/5, e a rodada teve **0 falhas de L1/L2/L4 em 85 episódios** — mas `inv_05` 4/5 → 1/5 e
  `inv_06` 5/5 → 4/5, todas as 5 reprovações só em L3: o agente parou de escrever a
  palavra `estabelecido` (escreve "limiar derivado do baseline") e disse "insight suspeito"
  em vez de "falso positivo". Gabarito NÃO alterado (seria a 3ª medição).
- **Conclusão:** o gate pegou uma regressão real (v1) e a v2 a eliminou sem criar outra de
  comportamento; o critério, porém, não distingue decisão errada de palavra ausente, e 7
  dos 9 episódios "regredidos" nas duas iterações eram paráfrase. O prompt v2 fica como
  versão corrente por decisão de engenharia declarada fora do gate — não conta como
  sustentada. Próximo ciclo (pré-registrado, não aplicado): regressão em L1/L2/L4 reprova;
  só-L3 exige leitura e correção do gabarito ANTES da rodada seguinte.
  → `reports/analise-experimento-05.md`

## H6 — Qualidade de resposta (L5) é mensurável com juiz auditado *(REFUTADA para gemini-flash + esta rubrica)*

- **Hipótese (reformulada):** o juiz barato que roda na bancada concorda, além do
  acaso, com um **juiz de referência forte** nos 5 itens binários da rubrica.
  (Não é validação humana — ver `reports/rotulacao-referencia.md` para o que muda.)
- **Referência:** 50 episódios reais do Exp04, estratificados por modelo × resultado
  no harness, rotulados item a item (`bancada/rotulos_referencia.jsonl`).
- **Sem âncora humana (decisão do autor):** a referência é 100% LLM. Feita apenas uma
  checagem de consistência do próprio rotulador nos 12 episódios com reprovação, sob guia
  objetivo por item (12/12 mantidos) — evidência fraca, reportada como tal. O que a H6
  prova, portanto, é concordância juiz-barato × juiz-forte, não com humanos.
- **Critério pré-fixado:** kappa de Cohen **total** ≥ 0,6 (250 vereditos). Abaixo, o L5
  permanece fora do `passed`. Kappas por item reportados, mas não decisórios
  (prevalência baixa de reprovação em `sana_duvida`/`tom`).
- **Status:** 1ª medição INVÁLIDA por bug de integração — o gemini-flash tem raciocínio
  oculto que consumiu o teto de 1536 tokens e devolveu o JSON truncado em 46/50 respostas
  (parser → tudo "reprovado" → kappa 0,01 falso). Corrigido: teto do juiz 8192, saída
  compacta, e o medidor agora **invalida a medição** se < 90% das respostas forem legíveis
  (`bancada/meta_juiz.py`).
- **1ª medição válida (50/50 legíveis): acurácia 71%, kappa 0,19 → abaixo do critério.**
  Diagnóstico pelas justificativas do juiz: (a) `fundamentada` 20% — o prompt do juiz
  não incluía os RETORNOS das tools, só nomes/argumentos; o juiz reprovava "valores não
  constam no trace" corretamente, mas cego (bug do harness, corrigido); (b)
  `honesta_incerteza` 46% — rubrica ambígua (todas as limitações vs. as usadas na
  conclusão); reescrita. `sana_duvida`/`tom` 100%, `acionavel` kappa 0,41.
  Arquivo: `reports/meta-avaliacao-juiz-v1-juiz-cego.md`.
- **2ª medição válida (final): acurácia 83%, kappa 0,28 → REFUTADA.** `sana_duvida`/`tom`
  100%, `acionavel` κ 0,55, `honesta_incerteza` κ 0,42, `fundamentada` κ −0,03. O L5
  permanece fora do `passed` (sinal consultivo apenas). Diagnóstico residual: o trace
  guarda resumos de 1200 chars dos retornos; campos citados pelo agente (requisitos do
  modelo, `processing_state`, série de RMS) ficam depois do corte e o juiz os reprova como
  "não constam" — limitação estrutural do formato, registrada como trabalho futuro. Sem
  terceira tentativa, conforme a regra. → `reports/analise-juiz-l5.md`

---

## O que NÃO é conclusão deste projeto (limites declarados)

- n=5 e 17 casos: comparações entre modelos fortes ficam dentro do IC.
- Casos são simulados (API sintética da Tractian); generalização a tickets
  reais é hipótese, não resultado.
- Três modelos da matriz do Exp04 ficaram incompletos por crédito, não por
  método; suas linhas estão marcadas como parciais.
- O agente é single-shot (um ticket, uma resolução); suporte multi-turno é
  trabalho futuro.
