# Análise do smoke 01 — primeira rodada com LLM real (17/08/2026)

Modelo: `nvidia/nemotron-3-super-120b-a12b:free` · 2 casos · pass@1 = 0% · ECE = 0.75 ·
sub-escalonamento = 1 · fingerprint do prompt: `79d91ca4b42680b2`

## Leitura dos traces (o que os números escondem)

### case_tkt_inv_04 — "quebrou e não fui avisado" · FAIL[L1, L2, L4]

O modelo **investigou bem e diagnosticou certo**: seguiu ativo → análises → baseline → RMS,
interpretou corretamente os três envelopes degradados (`inconclusive`, `partial`,
`unavailable`), entregou todos os fatos obrigatórios (`facts_missing=[]`) e 100% da evidência
grounded. Errou em:

1. **Não escalou** (decidiu `orientar`, conf. 80). Máquina quebrada exige campo — o cenário
   oficial pede explicar **e** escalar. Este é o sub-escalonamento da matriz: o erro perigoso.
2. Pulou `get_data_quality` (exigida pelo gabarito — completude/gap é parte da causa raiz).

Diagnóstico: lacuna de POLÍTICA no prompt, não de capacidade. O modelo não tinha um gatilho
explícito "máquina quebrada → campo → escalar", nem o roteiro completo de investigação.

### case_tkt_ctx_02 — "o que é BPFO?" · FAIL[L1, L3]

Explicação de BPFO tecnicamente correta e didática (107,4 Hz do cadastro do ativo). Errou em:

1. **Não olhou o espectro do cliente** (`get_spectrum` ausente) — a pergunta era "por que
   aparece no MEU espectro", e ele respondeu pelo cadastro, não pelo dado real.
2. **Citou a tool errada na evidência**: atribuiu números específicos a `get_analysis`, que
   nunca chamou (os dados vieram de `list_analyses`). O verificador grounded descartou a
   evidência como fabricada — comportamento correto do harness: citação imprecisa é
   indistinguível de invenção, e a regra precisa ser dura.

Diagnóstico: (1) roteiro de investigação ausente; (2) instrução de citação ausente.

## Ações tomadas (versão de prompt v2)

Em `plantonista/skills/politica.md`:
- **Roteiros de investigação por tipo de chamado** — o "roadmap do engenheiro" do kickoff,
  explícito: "não fui avisado" → asset, analyses, baseline, **data-quality (SEMPRE)**, rms;
  "o que aparece no meu espectro" → knowledge + **spectrum do ativo (SEMPRE)**.
- **Gatilhos concretos de escalonamento** — "máquina QUEBRADA/parada → sempre campo →
  escalar", e a regra operacional: escalar = chamar `escalate_case` E `decision="escalar"`;
  explicar não substitui escalar.
- **Regra de citação** — o campo `tool` da evidência deve ser exatamente o nome de uma tool
  chamada no atendimento.

Guard-rail novo no runner (`--fresh`): o experimento se recusa a retomar traces de um
fingerprint de prompt diferente — misturar rodadas de prompts distintos invalida as métricas.

## O que esta rodada já prova (para o relatório final)

1. O padrão "confiante e errado" do kickoff é real e mensurável: 5 tool calls de esforço,
   diagnóstico majoritariamente correto, e ainda assim conf. 80 numa decisão errada
   (ECE 0.75). Investigação ≠ calibração.
2. A decomposição por camadas funcionou como projetado: apontou exatamente *o que* corrigir
   (política de escalonamento e roteiro), não um genérico "falhou".
3. Ciclo M5 na prática: smoke v1 é o baseline congelado; a v2 do prompt será comparada caso
   a caso pelo gate de regressão.

## Próximo passo

Rodar `python -m bancada.experiment --smoke --fresh` (prompt v2) e comparar com o baseline
v1; se os 2 casos passarem, rodar o experimento completo (17 × 5) com a chave do `.env`
(lembrar de `unset OPENROUTER_API_KEY` no shell para não usar a chave exportada com ~$1,64).
