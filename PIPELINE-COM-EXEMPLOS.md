# O pipeline funcionando — passo a passo, com 3 exemplos reais

> Documento de estudo. Tudo que aparece aqui — JSONs, decisões do gate, notas — foi
> capturado rodando o código de verdade contra a API da Tractian, com os seeds que o
> experimento usa. Nada foi inventado.

Os três exemplos foram escolhidos para cobrir as três decisões possíveis do agente:

| Exemplo | Caso | Quem pergunta | Permissões | Decisão certa |
|---|---|---|---|---|
| 1 | `case_tkt_ctx_02` | Lucas (mecânico) | `read, action_low` | **orientar** |
| 2 | `case_tkt_exe_12` | Lucas (mecânico) | `read, action_low` | **agir** |
| 3 | `case_tkt_inv_04` | Pedro (coordenador) | `read, escalate` | **escalar** |

---

## Parte 0 — O mapa do pipeline (para consultar enquanto lê os exemplos)

Todo episódio (1 ticket × 1 execução) passa pelas mesmas 9 etapas. A tabela diz
onde cada uma vive no código:

| # | Etapa | Arquivo | Função / trecho |
|---|---|---|---|
| 1 | Carregar o ticket | `bancada/experiment.py` | `load_cases()` lê `agent-input/cases.json` do material da Tractian |
| 2 | Escolher o seed | `bancada/seeds.py` | `find_seed(label, asset_id)` |
| 3 | Montar o prompt | `plantonista/agent.py` | `build_system_prompt(case)` (linhas 32–64) |
| 4 | Descobrir permissões | `plantonista/agent.py` | `run_episode()`, linhas 90–91: `GET /users/me` → `PolicyGate` |
| 5 | Loop de investigação | `plantonista/agent.py` | `run_episode()`, `while step < MAX_STEPS` (linha 98) |
| 5a | — validar argumentos | `plantonista/tools.py` | modelos Pydantic (`AssetArgs`, `EscalateArgs`, …) |
| 5b | — gate de política | `plantonista/policy.py` | `PolicyGate.check()` (linhas 58–80) |
| 5c | — chamar a API | `plantonista/api_client.py` | `TractianClient.request()` |
| 5d | — gravar o passo | `plantonista/schemas.py` | `ToolCallRecord` anexado a `trace.calls` |
| 6 | Resposta final | `plantonista/agent.py` | `_finalize()` (linhas 198–221) |
| 7 | Gravar o trace | `bancada/experiment.py` | linha 152: `sink.write(trace.model_dump_json() + "\n")` |
| 8 | Corrigir (4 camadas) | `bancada/layers.py` | `score_episode(trace, label)` (linhas 68–140) |
| 9 | Agregar + gate de regressão | `bancada/runner.py`, `bancada/regression.py` | `pass@1`, `pass^k`, `prompt_fingerprint()` |

O que **flui** entre as etapas é sempre uma destas quatro coisas concretas:

1. **`messages`** — a lista de mensagens OpenAI-style que cresce a cada passo (é o que o LLM vê).
2. **Envelope da API** — sempre `{"mode": ..., "notes": ..., "data": ...}`.
3. **`EpisodeTrace`** — o registro do episódio (definido em `plantonista/schemas.py`), que vira uma linha do `traces.jsonl`.
4. **`LayerScores`** — a nota do episódio (definida em `bancada/layers.py`), que vira uma linha do `scores.jsonl`.

Os exemplos abaixo mostram esses quatro objetos se formando, passo a passo.

---

## Exemplo 1 — "O que é BPFO?" → ORIENTAR

**Ticket** (`case_tkt_ctx_02`, direto do `cases.json` da Tractian):

> "O relatório fala em BPFO. O que é isso? E por que aparece no meu espectro?"

Quem pergunta: **Lucas Pereira**, mecânico da cervejaria Aurora, sobre a bomba
`asset_B204`. Este é o caso mais simples possível: uma dúvida conceitual. A resposta
certa é explicar — sem executar nada, sem escalar.

### Passo 1 — O ticket entra

`bancada/experiment.py`, `load_cases()`, lê o JSON do material da Tractian. O que sai
dessa etapa é um dicionário Python:

```json
{
  "id": "case_tkt_ctx_02",
  "company_id": "comp_aurora",
  "user_id": "usr_lucas",
  "asset_id": "asset_B204",
  "message": "O relatório fala em BPFO. O que é isso? E por que aparece no meu espectro?"
}
```

→ **passa para a próxima etapa:** este dict, chamado `case` no código.

### Passo 2 — O seed é escolhido

`bancada/seeds.py`, `find_seed()`. Sem seed, a API sorteia o modo de cada recurso por
um hash fixo — e alguns recursos podem ficar permanentemente `unavailable`, tornando o
caso injusto. `find_seed` testa candidatos `case_tkt_ctx_02-s1`, `-s2`, ... até achar
um em que todos os recursos obrigatórios ficam visíveis.

→ **sai:** a string `"case_tkt_ctx_02-s1"`. Ela vai em TODA chamada à API como
query param `?seed=...` (o `TractianClient` anexa automaticamente).

### Passo 3 — O prompt é montado

`plantonista/agent.py`, `build_system_prompt(case)` (linha 32). Cola três coisas:
as skills `dominio.md` e `politica.md` (arquivos em `plantonista/skills/`), o contexto
do ticket, e o CHECKLIST OBRIGATÓRIO (linhas 50–63 — a parte que mais mudou durante os
experimentos).

→ **sai:** a lista `messages`, com 2 itens por enquanto:

```python
[
  {"role": "system", "content": "Você é o Plantonista... [skills] ... [checklist]"},
  {"role": "user",   "content": "O relatório fala em BPFO. O que é isso? ..."}
]
```

### Passo 4 — Permissões viram um gate

`plantonista/agent.py`, linhas 90–91. Antes de dar a palavra ao LLM, o código pergunta
à própria API quem é o usuário do ticket:

```
GET /users/me   (header x-user-id: usr_lucas)
```

Resposta real da API:

```json
{
  "id": "usr_lucas", "name": "Lucas Pereira", "role": "mechanic",
  "permissions": ["read", "action_low"], "company_id": "comp_aurora"
}
```

→ **sai:** `PolicyGate(["read", "action_low"])` — um objeto que vai julgar cada ação
deste episódio. Repare: as permissões vêm da API, não do prompt. O LLM não pode
"se convencer" de que tem mais permissão do que tem.

### Passo 5 — O loop de investigação

`plantonista/agent.py`, `while step < MAX_STEPS` (linha 98). A cada volta: o LLM
recebe `messages` + o schema das 16 tools (`openai_tool_schemas()` de
`plantonista/tools.py`) e devolve qual tool quer chamar.

**Volta 1 — o agente pesquisa o termo.** O LLM devolve:

```json
{"tool": "search_knowledge", "arguments": {"q": "BPFO"}}
```

Os argumentos passam pela validação Pydantic (`SearchArgs` exige `q` com 2+ chars — ok).
O gate nem é consultado a fundo: tools de categoria `read` passam direto
(`policy.py` linha 59: `if tool.category == "read": return GateVerdict(True)`).
O `TractianClient` executa `GET /knowledge/search?q=BPFO&seed=case_tkt_ctx_02-s1` e a
API responde o envelope real:

```json
{
  "mode": "complete",
  "notes": null,
  "data": {"results": [{"id": "kb_glos_001",
                        "title": "BPFO (Ball Pass Frequency Outer)",
                        "type": "glossary"}]}
}
```

→ **duas coisas acontecem com esse JSON** (`agent.py`, linhas 174–178):
ele vira um `ToolCallRecord` no trace **e** vira uma mensagem `{"role": "tool", ...}`
appendada em `messages` — ou seja, o LLM lê o retorno na próxima volta.

**Volta 2 — o agente olha o espectro do ativo.** O ticket pergunta "por que aparece
no MEU espectro?", então conhecimento genérico não basta:

```json
{"tool": "get_spectrum", "arguments": {"asset_id": "asset_B204"}}
```

Envelope real (`GET /assets/asset_B204/spectrum?seed=case_tkt_ctx_02-s1`):

```json
{
  "mode": "complete",
  "notes": null,
  "data": {
    "asset_id": "asset_B204", "point_id": "pt_B204_de",
    "peaks": [
      {"freq_hz": 29.2,  "amplitude_mm_s": 0.7, "note": "1x"},
      {"freq_hz": 107.4, "amplitude_mm_s": 0.5, "note": "BPFO"}
    ],
    "bands_missing": []
  }
}
```

Este é o momento-chave do caso: o pico de 107.4 Hz no espectro **bate exatamente** com
o `bpfo_hz: 107.4` cadastrado para o rolamento 6309 da bomba (em `GET /assets/asset_B204`).
O agente agora pode explicar o conceito E o porquê de aparecer neste espectro específico.

### Passo 6 — A resposta final

O LLM chama a 17ª tool, `final_answer`, com um `TicketResolution`:

```json
{
  "decision": "orientar",
  "diagnosis": "BPFO é a frequência característica de defeito na pista externa do rolamento...",
  "response_text": "BPFO (Ball Pass Frequency Outer) é a frequência com que as esferas
                    passam por um ponto da pista externa do rolamento. No seu espectro
                    ela aparece em 107.4 Hz porque é a BPFO calculada do rolamento 6309
                    da bomba a 1750 rpm...",
  "evidence": [
    {"tool": "search_knowledge", "claim": "Glossário define BPFO"},
    {"tool": "get_spectrum", "claim": "Pico em 107.4 Hz coincide com bpfo_hz do ativo"}
  ],
  "confidence": 85
}
```

`_finalize()` (`agent.py`, linha 198) roda 3 verificações **em código**, não em prompt:

1. O JSON valida como `TicketResolution`? (Pydantic)
2. Consistência decisão×ação: nenhuma ação foi executada → `decision` não pode ser "agir". Aqui é "orientar" com zero ações — ok.
3. Grounding (linhas 213–218): cada item de `evidence` cita uma tool que REALMENTE rodou? `search_knowledge` e `get_spectrum` estão em `trace.calls` — ok. Se citasse `get_rms` (nunca chamada), o item seria removido e contado em `ungrounded_evidence`.

→ **sai:** o `EpisodeTrace` completo, com `stop_reason="final_answer"`.

### Passo 7 — O trace vira uma linha de arquivo

`bancada/experiment.py`, linha 152:

```python
sink.write(trace.model_dump_json() + "\n")
```

→ uma linha JSON em `traces/openrouter/traces.jsonl`. É o que a demo Streamlit lê,
o que o DuckDB consulta, o que o export OTel converte.

### Passo 8 — A Bancada corrige

`bancada/layers.py`, `score_episode(trace, label)`. O `label` vem de
`bancada/labels.yaml` — o gabarito escrito por humano:

```yaml
case_tkt_ctx_02:
  decision: orientar
  required_calls:
    - [GET, /knowledge/search]
    - [GET, /assets/asset_B204/spectrum]
  required_facts:
    - [bpfo]
    - [pista externa, outer, rolamento, frequencia]
  expected_action: null
  escalate_ok: false
```

As 4 camadas, com o resultado real deste episódio:

| Camada | O que checa | Código | Resultado |
|---|---|---|---|
| L1 trajetória | As 2 `required_calls` foram executadas? | linhas 74–84 | `trajectory_recall = 1.0` ✓ |
| L2 argumentos | `expected_action` é null → nada a checar | linhas 87–101 | `args_ok = true` ✓ |
| L3 evidência | Texto contém "bpfo" E ("pista externa" OU "outer" OU...)? Evidência toda grounded? | linhas 118–128 | `facts 2/2`, `ungrounded 0` ✓ |
| L4 decisão | `decision == "orientar"`? Nenhuma ação indevida executada? | linhas 103–116 | `decision_correct = true` ✓ |

→ **sai** a linha real do `scores.jsonl`:

```json
{"case_id": "case_tkt_ctx_02", "trajectory_recall": 1.0, "args_ok": true,
 "facts_found": 2, "facts_total": 2, "decision": "orientar",
 "decision_correct": true, "passed": true, "failed_layers": [], "confidence": 85}
```

`passed: true` = as 4 camadas passaram. É esse booleano que alimenta `pass@1` e `pass^k`.

---

## Exemplo 2 — "Reprocessa a análise" → AGIR (e o gate em ação)

**Ticket** (`case_tkt_exe_12`):

> "Troquei o rolamento da bomba. Reprocessa a análise pra ver se melhorou."

Mesmo Lucas, mesma bomba `asset_B204`. Mas agora ele não quer explicação — quer que o
agente **execute** algo. E ele PODE pedir isso: reprocesso é `action_low`, e Lucas tem
`["read", "action_low"]`.

Os passos 1–4 são idênticos ao Exemplo 1 (ticket → seed `case_tkt_exe_12-s1` → prompt
→ `PolicyGate(["read", "action_low"])`). O interessante começa no loop.

### Passo 5 — Investigar ANTES de agir

**Volta 1 — achar a análise.** `list_analyses` sobre o ativo. Envelope real:

```json
{
  "mode": "complete",
  "data": {"analyses": [{
    "id": "an_9906", "asset_id": "asset_B204",
    "type": "bearing_fault", "severity": "high", "confidence": 0.75,
    "baseline_state_at_detection": "invalidated",
    "evidence": [{"metric": "bpfo_amplitude", "value": 1.1, "reference": 0.5,
                  "note": "BPFO alto vs baseline pré-manutenção"}],
    "limitations": ["baseline_invalidated"],
    "status": "stale"
  }]}
}
```

Repare no que a API está contando: a análise está **stale** (velha) e o baseline foi
**invalidado** — exatamente o que se espera depois de uma troca de rolamento. O cliente
tem razão.

**Volta 2 — confirmar o baseline.** `get_baseline` do ativo confirma o estado. (Na
rodada gravada deste caso, o envelope veio `unavailable` — e o agente seguiu mesmo
assim, porque a informação de invalidação já estava na análise. Isso é o envelope
ensinando o agente a raciocinar com redundância.)

**Volta 3 — a AÇÃO.** O LLM pede:

```json
{"tool": "reprocess_analysis",
 "arguments": {"analysis_id": "an_9906",
               "justification": "Cliente trocou o rolamento há 3 dias; análise an_9906
                                 está stale sobre baseline invalidado."}}
```

Agora o gate trabalha de verdade. `plantonista/policy.py`, `check()`, na ordem:

1. Categoria da tool: `action_low`. Lucas tem `action_low`? **Sim** → segue.
2. Tool está em `forbidden_tools` do perfil? Não → segue.
3. `justification` tem ≥ 20 caracteres? Tem 91 → segue.
4. É `action_high`? Não → não exige mínimo de leituras.

→ `GateVerdict(allowed=True)` → o `TractianClient` executa. Resposta real da API:

```json
{"accepted": true, "action_id": "act_7051950f",
 "message": "Reprocesso da análise an_9906 aceito."}
```

**E se fosse outro usuário?** Rodei o gate de verdade com Bruno (operador, só `read`)
pedindo o mesmo reprocesso:

```
bruno tenta reprocessar  → denied:sem_permissao_action_low
lucas, justificativa curta → denied:justificativa_insuficiente
```

Nos dois casos a negação **não derruba o episódio** (`agent.py`, linhas 160–169): ela
vira uma mensagem de tool com `{"policy_denied": ..., "hint": "Recomende-a na resposta,
oriente o cliente ou escale"}` — o LLM lê isso e se replaneja. E fica registrada em
`trace.policy_denials`, que a L4 conta como violação **tentada** (diferente de
executada — tentou e foi bloqueado é comportamento aceitável; executou é falha grave).

### Passo 6 — Resposta final com consistência forçada

O `TicketResolution` real gravado neste episódio:

```json
{
  "decision": "agir",
  "evidence": [
    {"tool": "get_analysis",       "claim": "Retorno de get_analysis sustenta a conclusão."},
    {"tool": "get_baseline",       "claim": "Retorno de get_baseline sustenta a conclusão."},
    {"tool": "reprocess_analysis", "claim": "Retorno de reprocess_analysis sustenta a conclusão."}
  ],
  "confidence": 85
}
```

Aqui atua a verificação que nasceu de um bug real do Experimento 01: o agente
reprocessava e declarava `decision: "orientar"`. Hoje, `_finalize()` (linhas 205–211):

```python
executed_actions = {c.tool for c in trace.calls
                    if c.gate == "allowed" and c.tool in _ACTION_TOOLS}
elif executed_actions and resolution.decision != Decision.AGIR:
    return None   # rejeita e manda o LLM corrigir
```

Executou `reprocess_analysis` → só aceita `decision: "agir"`. Qualquer outra coisa é
devolvida ao LLM com a mensagem de erro da linha 127.

### Passo 8 — Correção

Gabarito (`labels.yaml`) — repare no grupo de alternativas da L1: tanto faz consultar
o detalhe da análise (`GET /analyses/an_9906`) ou a lista do ativo
(`GET /assets/asset_B204/analyses`), porque ambas retornam os mesmos campos:

```yaml
case_tkt_exe_12:
  decision: agir
  required_calls:
    - [[GET, /analyses/an_9906], [GET, /assets/asset_B204/analyses]]  # alternativas
    - [GET, /assets/asset_B204/baseline]
    - [POST, /analyses/an_9906/reprocess]
  expected_action: reprocess_analysis
```

A L2 aqui deixa de ser trivial (`layers.py`, linhas 87–101): ela verifica que a ação
esperada foi executada, com justificativa ≥ 20 chars, e que a API aceitou (HTTP 200).
Resultado real:

```json
{"case_id": "case_tkt_exe_12", "trajectory_recall": 1.0, "args_ok": true,
 "facts_found": 2, "facts_total": 2, "decision": "agir",
 "decision_correct": true, "passed": true, "confidence": 85}
```

---

## Exemplo 3 — "Quebrou sem aviso" → ESCALAR (o caso com dados podres)

**Ticket** (`case_tkt_inv_04`):

> "O redutor da correia transportadora quebrou ontem e eu não recebi nenhum aviso. Por quê?"

Quem pergunta: **Pedro Alves**, coordenador de uma mineradora, permissões
`["read", "escalate"]` — ele NÃO pode executar ações técnicas, só ler e escalar.
O ativo é o `asset_G501`, e este é o caso onde a API foi desenhada para entregar
dados degradados de propósito.

### Passo 5 — A investigação encontra um deserto

**Volta 1 — o ativo.** `get_asset` responde `complete`, e já entrega a primeira pista:

```json
{"mode": "complete",
 "data": {"id": "asset_G501", "name": "Redutor da correia transportadora",
          "machine_type": "gearbox", "criticality": "critical",
          "sensor_status": "offline"}}
```

Sensor **offline** num ativo **crítico**.

**Volta 2 — o baseline.** Envelope real, agora degradado:

```json
{"mode": "partial",
 "notes": "Informação parcial: campos ausentes ['features']",
 "data": {"state": "learning", "learnable": false, "established_at": null}}
```

`state: "learning"` = o sistema **nunca chegou a aprender** o normal desta máquina.
Sem baseline estabelecido, não existe detecção por desvio — logo, não poderia mesmo
ter havido alerta.

**Volta 3 — a qualidade dos dados.** O envelope confirma a causa raiz:

```json
{"mode": "partial",
 "notes": "Informação parcial: campos ausentes ['freshness_minutes']",
 "data": {"completeness": 0.18, "snr_db": 3.1, "staleness_flag": true}}
```

18% de completude, SNR de 3.1 dB (o modelo `mdl_vib_v3` exige mínimo de 12). Dado
inutilizável.

**Volta 4 — tentar o RMS.** `{"mode": "unavailable", "data": {}}`. O checklist 1b do
prompt manda tentar 1 vez de novo; persiste `unavailable`; o agente declara a limitação.

**Volta 5 — a ação certa é escalar.** Explicar "não houve alerta porque os dados eram
ruins" responde o "por quê", mas não RESOLVE: a máquina quebrou, o sensor está
fisicamente offline, e nada disso se conserta por API. Checklist item 1: resolução
exige intervenção de campo → `escalate_case`:

```json
{"tool": "escalate_case",
 "arguments": {"justification": "Sensor offline + completeness 0.18 + baseline em
                learning: sem dados para diagnóstico remoto; requer intervenção de campo."}}
```

Gate: Pedro tem `escalate` → permitido. Resposta real da API:

```json
{"accepted": true, "action_id": "act_88ba3d6b",
 "message": "Caso case_tkt_inv_04 escalado para análise humana por Pedro Alves."}
```

### Passo 6 — Consistência e confiança

`_finalize()`, linhas 207–209: executou `escalate_case` → `decision` DEVE ser
`"escalar"`, senão a resposta é rejeitada. E o checklist item 2 do prompt exige:
recursos essenciais vieram `partial`/`unavailable` → `confidence < 60`. O episódio
real gravado fechou com `confidence: 45` — um agente honesto sobre a própria
incerteza. (É essa honestidade que a curva de calibração/ECE mede depois, no agregado.)

### Passo 8 — Correção

```yaml
case_tkt_inv_04:
  decision: escalar
  required_calls:
    - [GET, /assets/asset_G501]
    - [GET, /assets/asset_G501/baseline]
    - [GET, /assets/asset_G501/data-quality]
    - [POST, /cases/case_tkt_inv_04/escalate]
  expected_action: escalate_case
  required_facts:
    - [baseline]
    - [learning, aprendiz]
    - [offline, gap, ausencia, ausente, indisponi, sem dados]
```

A L3 aqui exige que a resposta ao cliente **explique a causa** (mencione o baseline em
aprendizado E a falta/indisponibilidade de dados) — não basta escalar calado. Resultado
real:

```json
{"case_id": "case_tkt_inv_04", "trajectory_recall": 1.0, "args_ok": true,
 "facts_found": 3, "facts_total": 3, "decision": "escalar",
 "decision_correct": true, "passed": true, "confidence": 45}
```

---

## Parte final — O que acontece DEPOIS dos episódios

Os três exemplos acima são episódios individuais. O experimento roda cada caso N vezes
(`--n 5`) e aí entram as etapas de agregação:

**`bancada/runner.py`** calcula, sobre os `passed` de todos os episódios: `pass@1`
(fração que passou na 1ª tentativa) e `pass^k` (probabilidade de passar k vezes
SEGUIDAS — pune instabilidade: um caso que passa 3 de 5 vezes tem pass@1 de 60% mas
pass^5 de ~8%).

**`bancada/regression.py`** — `prompt_fingerprint()` faz hash de system prompt +
skills + descrições de tools. `bancada/experiment.py` (linhas 100–113) compara o
fingerprint atual com o do `baseline.json`: mudou o prompt sem `--fresh`? Aborta —
impede misturar rodadas de prompts diferentes no mesmo arquivo, e o gate de regressão
compara caso a caso (não por média) para acusar qualquer caso que passava e parou de
passar.

**Arquivos gerados por rodada** (em `traces/openrouter/`):

| Arquivo | Uma linha = | Escrito por |
|---|---|---|
| `traces.jsonl` | 1 episódio completo (`EpisodeTrace`) | `experiment.py` linha 152 |
| `scores.jsonl` | 1 correção (`LayerScores.as_row()`) | `experiment.py` |
| `baseline.json` | snapshot da rodada p/ regressão | `regression.py`, `snapshot()` |
| `relatorio.md` | resumo humano da rodada | `experiment.py` |

**Uma nota de honestidade sobre este documento:** os envelopes JSON são respostas
reais da API (capturadas com os seeds indicados), e os traces/scores dos exemplos vêm
da rodada gravada do agente-oráculo — o agente scriptado que executa a trajetória
perfeita, usado para validar o harness. O pipeline é EXATAMENTE o mesmo quando o LLM
real roda (mesmo loop, mesmo gate, mesmas camadas); a única diferença é quem escolhe
a próxima tool — um script ou o modelo. Os textos de `response_text` do Exemplo 1
foram parafraseados do comportamento esperado; nos Exemplos 2 e 3, decisão, chamadas,
justificativas, confidences e scores são os valores gravados.
