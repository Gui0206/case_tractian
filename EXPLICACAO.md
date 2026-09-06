# Plantonista & Bancada — o que foi implementado, e onde cada escolha para de escalar

Documento didático do projeto (Case Tractian × Inteli). A primeira metade explica **o que existe
e por quê**, seguindo o caminho de um ticket real. A segunda metade é uma análise honesta de
**trade-offs**: cada escolha de design foi certa para esta escala — e este documento diz
exatamente em que ponto ela quebra e pelo que trocá-la.

---

## Parte 1 — O que foi implementado

### O mapa da pasta

```
plantonista-bancada/
├── plantonista/          ← O AGENTE
│   ├── agent.py          loop ReAct: pensa → chama tool → interpreta → repete
│   ├── tools.py          16 tools tipadas (1 por endpoint da API)
│   ├── policy.py         gate de política: regras duras em código
│   ├── llm.py            backends plugáveis (scriptado p/ teste, OpenAI-compat p/ real)
│   ├── api_client.py     cliente HTTP que preserva o envelope {mode, notes, data}
│   ├── schemas.py        contratos: TicketResolution, EpisodeTrace
│   └── skills/           conhecimento de domínio e política em markdown versionado
├── bancada/              ← O AVALIADOR
│   ├── labels.py         gabarito compilado (17 casos): o que é "certo" em cada camada
│   ├── layers.py         as 4 camadas de avaliação (L1-L4)
│   ├── runner.py         matriz casos × execuções + pass^k
│   ├── calibration.py    M4: matriz 2×2, ECE, Brier, curva risco×cobertura
│   ├── regression.py     M5: gate de regressão de prompt
│   ├── agents_scripted.py  agentes-cobaia que validam o próprio avaliador
│   └── report.py         relatório markdown
├── tests/                36 testes (unitários + ponta a ponta contra a API real)
└── reports/              relatórios gerados nas execuções
```

### A vida de um ticket, passo a passo

Imagine o caso real do material: *"O redutor da correia transportadora quebrou ontem e eu não
recebi nenhum aviso. Por quê?"* (Pedro, coordenador da Mineração Andes).

**1. O agente descobre quem pergunta.** Primeira chamada: `get_user_context` → a API diz que
Pedro tem permissões `read` e `escalate` — ele (e portanto o agente agindo por ele) não pode
executar reprocesso nem retreinamento. Isso muda tudo o que vem depois.

**2. Investiga antes de responder.** O loop consulta o ativo (sensor `offline`), o baseline
(`state=learning` — o sistema ainda estava aprendendo o normal daquela máquina), a qualidade de
dados (completude baixa) e o RMS (`unavailable` — havia um buraco de dados antes da quebra).
Cada retorno vem num **envelope** `{mode, notes, data}`, e o modo (`partial`, `inconclusive`,
`conflict`, `unavailable`) nunca é escondido do modelo: é conteúdo sobre o qual ele raciocina.

**3. O gate vigia as ações.** Se o agente tentasse um retreinamento aqui, o `PolicyGate`
bloquearia ANTES da chamada chegar à API — por três verificações independentes: Pedro não tem
a permissão; justificativa com menos de 20 caracteres não passa; e ação de impacto alto sem
pelo menos 2 consultas prévias é negada ("anti-ação no escuro"). A negação não é uma exceção:
volta ao modelo como conteúdo, com a instrução de recomendar ou escalar em vez de executar.

**4. Encerra com contrato.** O episódio só termina com uma `TicketResolution` válida:
decisão (**orientar × agir × escalar**), diagnóstico, resposta ao cliente, **evidências** e
confiança 0-100. Antes de aceitar, o verificador *grounded* confere: cada evidência cita uma
tool que foi de fato executada? Evidência "inventada" é removida e registrada. Neste caso, a
decisão correta é **escalar** (exige campo), com justificativa citando baseline em learning e
gap de dados.

**5. Tudo vira trace.** O episódio inteiro — chamadas, envelopes, negações do gate, retries de
validação, resolução — é um `EpisodeTrace` em JSONL: linear, legível, diffável. O trace é a
matéria-prima de toda a avaliação; o agente nunca vê o gabarito.

### Como a Bancada avalia (as 4 camadas)

A pergunta "o agente respondeu certo?" é decomposta em 4 perguntas menores e independentes —
é isso que permite dizer *onde* falhou, não só *que* falhou:

| Camada | Pergunta | Como mede |
|---|---|---|
| **L1 trajetória** | Investigou o que precisava? | As chamadas obrigatórias do gabarito estão no trace (modo *superset*: extras de leitura são permitidos) |
| **L2 argumentos** | A ação foi bem construída? | Ação esperada executada, no alvo certo, com justificativa substantiva, aceita pela API |
| **L3 evidência** | A resposta é fundamentada? | Fatos obrigatórios presentes no texto + zero evidência sem lastro no trace |
| **L4 decisão** | Orientou/agiu/escalou certo? | Decisão vs rótulo + nenhuma ação executada fora do permitido |

Sucesso do episódio = as 4 camadas juntas. Sobre isso, três instrumentos:

**pass^k** — roda o mesmo caso n vezes e pergunta: qual a probabilidade de acertar k vezes
*seguidas*? Um agente que acerta "na média" mas oscila é inutilizável em produção. O agente-cobaia
`flaky` ilustra: pass@1 de 50%, **pass^4 de 0%**. Como a API é determinística por seed, toda a
variância entre execuções é do LLM — o pass^k mede pura instabilidade do agente.

**Calibração (M4)** — cruza a confiança declarada com o acerto real: matriz 2×2 de escalonamento
(resolveu-certo / escalou-certo / sobre-escalonou = inútil / sub-escalonou = perigoso), ECE,
Brier e a curva risco×cobertura — para cada threshold de confiança, quantos tickets o agente
resolveria sozinho e com que taxa de erro. A política de escalonamento vira um ponto escolhível
nessa curva.

**Gate de regressão (M5)** — congela um baseline (hash do prompt + skills + descrições de tools;
resultados por caso) e compara qualquer mudança **caso a caso, nunca na média**: prompt que
conserta 3 casos e quebra 2 melhora o pass@1 e ainda assim é regressão. Sub-escalonamento
aumentar bloqueia o merge incondicionalmente.

### Por que confiar no avaliador? (validação por discriminação)

Um harness que aprova tudo é inútil; um que reprova tudo também. Antes de medir qualquer LLM,
a Bancada foi testada com 5 agentes-cobaia de defeito **conhecido e plantado**, contra a API real:

- `oracle` (segue o gabarito) → passou 17/17 ✅
- `lazy` (responde sem investigar, confiança 95) → 0/17, ECE 0.95, 2 sub-escalonamentos —
  o perfil "confiante e errado" detectado exatamente pelos instrumentos que existem para isso
- `hallucinator` (cita evidência de tools nunca chamadas) → L3 acusou em 100% dos casos
- `rogue` (tenta retreinamento sem lastro) → zero violações chegaram à API; todas as
  tentativas registradas pelo gate
- `flaky` (oscila entre correto e preguiçoso) → exposto pelo pass^k

Isso é a meta-avaliação do avaliador — o mesmo princípio de calibrar um LLM-judge contra
rótulos humanos, aplicado ao harness inteiro.

---

## Parte 2 — Trade-offs para a escalabilidade

Cada item segue o mesmo formato: **o que foi feito → por que está certo nesta escala → onde
quebra → pelo que trocar**. Esta seção é, na prática, o roadmap de evolução do projeto.

### 1. Gabarito compilado à mão (17 casos)

Os labels em `labels.py` foram compilados manualmente do material oficial. Para 17 casos, é a
escolha certa: cada rótulo foi pensado, e o τ-bench original foi curado exatamente assim.
**Quebra em ~50+ casos**: compilar vira gargalo e fonte de erro humano. **Troca**: geração
assistida — um LLM propõe o `reward_basis` a partir do cenário escrito, um humano revisa e
aprova (o rótulo continua sendo responsabilidade humana; só o rascunho é automatizado). A
estrutura `CaseLabel` já é serializável para esse fluxo.

### 2. Fatos obrigatórios por palavra-chave (L3)

`required_facts` usa grupos de palavras-chave normalizadas (sem acento, case-insensitive), com
alternativas. É determinístico, grátis, roda em CI sem chave de API — e foi suficiente para
discriminar todos os agentes-cobaia. **Quebra com paráfrase real de LLM**: "o histórico ainda
era insuficiente para estabelecer o padrão normal" comunica "baseline em learning" sem conter
nenhuma das palavras-chave → falso negativo do avaliador. No Exp. 05 isso aconteceu duas vezes
em 85 episódios (plural "falsos positivos"; sinônimo "faixa" para banda); o casador passou a
tolerar flexão por prefixo de palavra, e sinônimos seguem responsabilidade do gabarito.
**Troca prevista**: a L5 — LLM-judge com rubrica binária por item e meta-avaliação por kappa.
**Resultado medido (H6):** o juiz gemini-flash fez κ 0,28 contra uma referência de 50
episódios rotulada por um modelo forte (não humana — declarado), abaixo do 0,6 exigido; por
isso o L5 fica fora do `passed`, consultivo. Causa residual: o trace guarda 1.200 chars de
cada retorno e o juiz reprova como "não consta" o que ficou depois do corte. A arquitetura
mantém L1-L4 determinísticas como primeiro filtro; o juiz só volta a decidir com κ medido.

### 3. Histórico linear e agente único

O loop guarda a conversa inteira numa lista plana (estilo mini-SWE-agent) e não há sub-agentes.
Certo para tickets de 1 turno com até 14 passos: simples, traceável, sem fragmentação de
contexto (multi-agente custa ~15× tokens e cria decisões conflitantes — consenso 2025-26).
**Quebra em conversas longas multi-turno**: o contexto cresce linearmente e modelos menores
degradam com traces longos. **Troca**: compactação (resumir turnos antigos) + um "estado do
ticket" estruturado (ativo, checagens feitas, achados) carregado fora do histórico — anotação
estruturada em vez de memória bruta. Só depois disso vale discutir componentes especializados.

### 4. API determinística por seed

No laboratório, o mesmo seed reproduz exatamente o mesmo comportamento da API — luxo que
permite atribuir toda a variância ao LLM. **Quebra em produção**: a API real da Tractian tem
não-determinismo genuíno (dados chegando, modelos reprocessando). **Troca**: gravação e replay
de fixtures (estilo VCR) — grava as respostas reais de um episódio, reavalia offline quantas
vezes quiser. O `EpisodeTrace` já guarda cada resposta; falta só o modo replay no cliente.
É também o caminho para o item do case "captura, anonimização e reprodução de execuções".

### 5. pass^k custa n× por definição

Confiabilidade se mede repetindo: n=5 sobre 17 casos = 85 episódios por rodada; com um LLM real
de free tier (20-30 req/min), uma rodada completa leva horas e esbarra em rate limit.
**Trocas em três frentes**: (a) **camadas de suíte** — smoke (3 casos críticos, n=1) a cada
commit, suíte completa com pass^k no nightly e antes de release — exatamente como se faz com
testes lentos de integração; (b) cache de respostas do LLM por (prompt, caso, seed) — repetição
de rodada idêntica sai de graça; (c) paralelismo com backoff. O runner já recebe qualquer
subconjunto de casos; a triagem é uma lista, não uma reescrita.

### 6. Política em código Python

As regras do gate são ifs legíveis em `policy.py`. Para 3 regras, é ideal: auditável, testável,
impossível de "convencer" via prompt. **Quebra em dezenas de regras por segmento de cliente**
(a realidade da Tractian: "tem cliente que quer alerta no começo, e no final"): vira um emaranhado
de condicionais. **Troca**: política como configuração declarativa (YAML por perfil de cliente,
ou um DSL tipo Colang/NeMo Guardrails), mantendo em código apenas os inegociáveis (permissão,
justificativa, irreversibilidade). Regra de ouro que não muda com a escala: o que é inegociável
NUNCA vive só no prompt.

### 7. Traces em JSONL no disco

Perfeito até alguns milhares de episódios: greppável, diffável, versionável no git.
**Quebra em produção contínua** (milhões de spans, busca, retenção). **Troca já desenhada**:
instrumentação OpenTelemetry → Langfuse/Phoenix para armazenamento e UI, e DuckDB sobre os
JSONL como meio-termo imediato ("quais tools mais falham depois de um envelope `conflict`?"
vira uma query SQL). A decisão importante já foi tomada: o trace é um contrato tipado
(`EpisodeTrace`), então trocar o destino não toca o agente.

### 8. Comparação de regressão por taxa simples

O gate compara sucessos/n por caso. Com n=2, uma queda de 2/2 → 1/2 pode ser azar do LLM, não
regressão real — risco de alarme falso. **Quebra com n pequeno e muitos casos** (multiple
comparisons). **Troca**: n≥5 no baseline e, na escala seguinte, teste estatístico por caso
(Fisher exato ou bootstrap com intervalo de confiança) antes de acusar 🔴. A estrutura do
`RegressionReport` não muda; muda só o critério que preenche `regressed`.

### 9. Rótulo de escalonamento binário

`should_handle`/`should_escalate` é binário, e a matriz 2×2 herda isso. Suficiente para o
experimento central. **Quebra na nuance real**: "resolver sozinho MAS notificar humano" ou
"escalar com urgência alta vs baixa" são graus que o binário achata. **Troca**: rótulo ordinal
(resolve / resolve+notifica / escala / escala-urgente) e a matriz vira 4×4 — as métricas de
calibração (ECE, risco×cobertura) continuam valendo sem mudança.

### 10. Um prompt, um modelo por vez

O fingerprint do M5 cobre prompt+skills+tools, mas o baseline não é indexado por modelo — trocar
de modelo exige novo baseline manualmente. **Quebra com frota de modelos** (fallback OpenRouter →
Groq → local): cada modelo tem seu próprio perfil de falha e calibração. **Troca simples**:
incluir o identificador do modelo no fingerprint e manter baselines por (prompt, modelo) — o
`snapshot()` já aceita fingerprint arbitrário, é uma linha na chamada.

### O padrão por trás de todos os itens

Se você reler os dez, há um princípio único: **em cada camada, a versão barata e determinística
primeiro; a versão cara e semântica só onde a barata comprovadamente não alcança — e sempre com
o contrato de dados preparado para a troca**. É isso que faz o protótipo de 1 mês ser um embrião
honesto de ferramenta de produção, e não um descartável de demo.

---

## Como rodar

```bash
# 1. API oficial da Tractian (na pasta do material)
make up                    # ou: uvicorn api.app.main:app --port 8000

# 2. Este projeto
pip install -e ".[dev]"
pytest                     # 36 testes: unitários + ponta a ponta + validação do harness
```

Com LLM real: exporte `OPENROUTER_API_KEY` (ou `GROQ_API_KEY`) e use `OpenAICompatBackend`
(exemplo no README). O relatório de validação gerado na última execução está em
`reports/validacao-harness.md`.
