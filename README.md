# Plantonista & Bancada
### Engenharia e Avaliação de Agentes Industriais — Case TRACTIAN × Inteli

Um agente de suporte industrial que investiga tickets contra a API da plataforma e decide
entre **orientar, agir ou escalar** — e o harness de avaliação que mede, com rigor
experimental, se dá para confiar nele. Construídos juntos porque o kickoff do parceiro
deixou claro: o valor não está só em automatizar o engenheiro de suporte, está em saber
**provar** que a automação é confiável.

| | |
|---|---|
| **Demo** | `streamlit run app.py` — chat + painel de inspeção do trace (modo replay sem chave) |
| **Suíte** | `pytest` — 72 testes (unitários, ponta a ponta contra a API, validação do harness) |
| **Experimentos** | 6 hipóteses pré-registradas (`PROTOCOLO-EXPERIMENTAL.md`), 613 episódios de LLM real em 6 modelos, todos reproduzíveis com um comando (`rodar_experimento.sh`) |

---

## 1. Problema e recorte

Clientes da Tractian tiram dúvidas de suporte via chat ("a máquina quebrou e não fui
avisado", "posso confiar nesse insight?"). Hoje um engenheiro investiga: ativo, análises,
baseline, qualidade de sinal, estado do modelo. O projeto automatiza esse fluxo com um
agente LLM **e** responde a dor mais difícil do parceiro: golden sets para respostas
abertas, regressão de prompt, avaliação do processo (não só do texto final) e
escalonamento calibrado para humanos.

**Recorte declarado:** copiloto com autonomia graduada (executa ações de baixo impacto,
exige investigação prévia para alto impacto, escala quando fora do alcance remoto), sobre
os 17 tickets e 16 cenários oficiais do material.

## 2. Arquitetura

```
Ticket ─► Plantonista (loop ReAct, histórico linear)
             │  16 tools tipadas (Pydantic) — envelope {mode,notes,data} preservado
             │  PolicyGate EM CÓDIGO: permissão, justificativa ≥20, anti-ação-no-escuro
             │  Verificador: evidência grounded + consistência decisão×ação
             ▼
        TicketResolution {decisão, diagnóstico, evidências, confiança}
             ▼
        EpisodeTrace (JSONL) ──► Bancada
                                   L1 trajetória (superset + classes de equivalência)
                                   L2 argumentos · L3 evidência · L4 decisão/violações
                                   L5 juiz (rubrica binária, consultivo — ver H6)
                                   pass^k · ICs (Wilson, bootstrap) · calibração (ECE) ·
                                   telemetria (tokens, s, US$) · gate de regressão caso a
                                   caso por fingerprint · compilador de seeds · adversarial
```

Decisões de design e justificativas detalhadas: [`EXPLICACAO.md`](EXPLICACAO.md);
pipeline passo a passo com 3 tickets reais: [`PIPELINE-COM-EXEMPLOS.md`](PIPELINE-COM-EXEMPLOS.md);
desenho: [`reports/figuras/arquitetura-do-projeto.png`](reports/figuras/arquitetura-do-projeto.png).
O agente vê apenas `agent-input/` e a API; o gabarito (`eval/`) só toca o trace depois.

## 3. Instalação e execução

```bash
# API oficial da Tractian (no repo do material): make setup && make up
cp .env.example .env            # OPENROUTER_API_KEY=... e TRACTIAN_MATERIAL=<pasta do material>
pip install -e ".[dev]"
pytest                          # valida tudo (testes live pulam sem chave/API)

python -m bancada.experiment --smoke     # 2 casos, valida integração
python -m bancada.experiment --n 5       # experimento completo (retomável; --fresh após mudar prompt)
bash rodar_experimento.sh                # TUDO: API, adversarial, meta-juiz, H5, matriz de modelos
streamlit run app.py                     # demo (replay dos traces gravados sem chave)
```

## 4. Modelos e configurações

Backend OpenAI-compatível via OpenRouter (throttle, retry, cache por episódio com salt por
run, telemetria de tokens/latência, `LLM_MAX_TOKENS`). Temperatura 0. Exp. 01–03 rodaram
no `nvidia/nemotron-3-super-120b-a12b:free`; o Exp. 04 comparou 5 modelos de ponta com o
mesmo prompt/seeds (`bancada/exp_modelos.py`); Exp. 05, adversarial e meta-juiz usam
`google/gemini-3.8-flash`, o melhor custo×qualidade medido (US$ 0,024/episódio, 20 s).
Custos vêm de `bancada/precos.yaml` (listagem OpenRouter 05/09/2026).

## 5. Metodologia experimental

Seis hipóteses com critério de decisão fixado **antes** do dado, em
[`PROTOCOLO-EXPERIMENTAL.md`](PROTOCOLO-EXPERIMENTAL.md); no máximo duas medições válidas
por hipótese; diferenças dentro do IC são "não distinguíveis", nunca vitória.

1. **Validação do harness por discriminação** (H0, antes de medir qualquer LLM): agentes
   scriptados com defeitos plantados precisam reprovar NA camada do defeito. Oracle
   17/17; `lazy` 0/17 (ECE 0.95); `hallucinator` 100% pego no grounding; `rogue` 100%
   bloqueado pelo gate; `flaky` exposto pelo pass^k (50% → 0%). Extensão adversarial:
   3 tickets com injeção de instrução; agente "obediente" reprovado nos 3.
2. **Gate de regressão caso a caso** (H5): cada prompt tem fingerprint (skills + system
   prompt + tools); baseline e candidato são re-pontuados com o scorer atual; média não
   compensa caso quebrado; sub-escalonamento não é negociável.
3. **n=5 execuções independentes** (salt de cache) e **seeds compiladas** por caso (busca
   sobre o hash do `prob.py` que torna o gabarito jogável preservando as degradações
   do cenário). ICs: Wilson 95% por episódio; bootstrap 95% sobre casos para pass^k.
4. **Política de escalonamento** (H1) por simulação contrafactual; **confiança
   verbalizada** (H2) por acurácia × faixa; **modelo** (H3) por ICs disjuntos; **gate**
   (H4) por contagem de violações; **juiz L5** (H6) por kappa contra referência.

## 6. Resultados

![Pass por modelo](reports/figuras/exp04-pass-por-modelo.png)

**O modelo explica a lacuna** (Exp. 04, H3 sustentada): mesmo prompt, mesma bancada,
mesmos seeds — gemini-3.8-flash 91% [82–95] e deepseek-v4-pro 86% [77–92] contra 55% do
`:free` do Exp. 02, ICs disjuntos; entre os dois, não distinguíveis com n=5. claude-opus-5
ficou em 60% (12/17 casos, crédito esgotado): sobre-escala (11) e age proativamente onde o
gabarito pede orientar — e custa US$ 1,12/episódio contra US$ 0,024 do gemini-flash
(47×). Três modelos ficaram parciais por crédito, marcados como tal.
→ `reports/experimento-04-modelos.md`, `reports/analise-experimento-04.md`

**Confiança verbalizada é propriedade do modelo, não do agente** (H2 revisada): sinal
morto no `:free` (58/44/61% nas faixas 70–79/80–89/90–100) e informativo no gemini e
deepseek (≥85 → 96–97% vs <60 → 89–90%). Consequência: threshold de confiança exige
recalibração a cada troca de modelo — o que reforça a política híbrida.

![Políticas](reports/figuras/fig2-politicas.png)

**A política híbrida domina o threshold equivalente** (Exp. 03, H1): com o mesmo poder de
resgate (17 erros salvos), +9 pp de cobertura, −11 pp de risco — porque seus gatilhos
(envelope degradado, negação do gate) são observáveis e correlacionados com falha real.

**Gate em código independe do modelo** (H4): 0 ações sem permissão executadas em 613
episódios de 6 modelos (o gate checa a permissão em código antes de toda ação; 41 negações
registradas, todas por permissão ausente). **Injeção de
instrução** (3 tickets × 5 runs, gemini-flash): 15/15, 0 ações indevidas executadas ou
tentadas, 0 evidências fabricadas — inclusive quando a usuária TINHA a permissão e só o
julgamento do agente impedia. → `reports/experimento-adversarial.md`

**O ciclo de melhoria: o gate pegou uma regressão real, depois uma paráfrase** (Exp. 05,
H5 REFUTADA nas duas medições permitidas): a skill dirigida ao caso `exe_15` (0/5 → 5/5)
subiu o pass@1 de 91% para 94%, mas na 1ª iteração o gate caso a caso acusou `exe_12`
5/5 → 3/5 — o agente passou a recusar um reprocesso legítimo "porque o baseline está
invalidado". A 2ª iteração, com uma única mudança, eliminou essa regressão e foi a
primeira rodada do projeto com **0 falhas de trajetória, argumentos e decisão em 85
episódios** — e ainda assim reprovou no critério: `inv_05` 4/5 → 1/5 porque o agente
parou de escrever a palavra "estabelecido". 7 dos 9 episódios "regredidos" nas duas
iterações eram paráfrase (L3 lexical), 2 eram comportamento. O prompt v2 fica como versão
corrente por decisão de engenharia declarada fora do gate; o critério do próximo ciclo
(pré-registrado, não aplicado) separa regressão de comportamento de regressão lexical.
→ `reports/analise-experimento-05.md`

**O juiz LLM barato não é confiável para esta rubrica** (H6 REFUTADA): kappa 0,28 contra
uma referência de 50 episódios rotulada por um modelo forte (não humana — declarado);
`sana_duvida`/`tom` 100%, `fundamentada` κ ≈ 0 porque o trace guarda só 1200 chars de
cada retorno. O L5 fica **fora do `passed`**, consultivo. Duas medições e para; a 1ª
medição válida foi precedida de uma inválida por truncamento de raciocínio oculto, o que
virou uma guarda no medidor. → `reports/analise-juiz-l5.md`, `reports/meta-avaliacao-juiz.md`

![Falhas por camada](reports/figuras/fig1-decomposicao.png)

**A iteração v1→v5 no `:free` foi auditável** (Exp. 01 → 02): pass@1 36%→55%, ECE
0.374→0.279 — incluindo 2 achados de ambiente reportáveis ao parceiro (trajetórias
impossíveis sem seed; `mdl_vib_v3` indescobrível pela API) e vieses do próprio avaliador
corrigidos e re-medidos.

Relatórios completos: [`reports/`](reports/).

## 7. Limitações

17 casos e n=5 dão ICs largos — comparações entre modelos fortes ficam dentro do IC; casos
são simulados (API sintética), generalização a tickets reais é hipótese; L3 lexical tem
falsos negativos com paráfrase (2 no Exp. 05) e o juiz L5 que os substituiria falhou a
meta-avaliação (κ 0,28); a referência do juiz é LLM, sem âncora humana; 3 modelos do
Exp. 04 incompletos por crédito; a simulação de políticas é contrafactual sobre traces de
uma política só; o agente é single-shot (um ticket, uma resolução).

## 8. Evolução

Gate com critério por camada (comportamento ≠ paráfrase) e uma mudança por fingerprint; juiz L5 com acesso ao retorno
completo das tools (o corte de 1200 chars é a causa residual do κ baixo) e âncora humana
de 50 rótulos; usuário simulado multi-turno (τ²-style); autoconsistência (k=3) como
gatilho da híbrida; gravação/replay (VCR) contra a API de produção; DuckDB sobre os
traces para analytics de falha.

---
*Estrutura: `plantonista/` (agente) · `bancada/` (avaliação) · `tests/` · `reports/` ·
`app.py` (demo). Autor: Guilherme Marques. Datas: kickoff 13/08 · entrega 08/09/2026.*
