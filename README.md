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
| **Suíte** | `pytest` — 52 testes (unitários, ponta a ponta contra a API, validação do harness) |
| **Experimentos** | 3 formais, 170 episódios de LLM real, todos reproduzíveis |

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
                                   L5 juiz (rubrica binária + júri, plugável)
                                   pass^k · calibração (ECE, risco×cobertura) · gate de
                                   regressão por fingerprint · compilador de seeds
```

Decisões de design e justificativas detalhadas: [`EXPLICACAO.md`](EXPLICACAO.md).
O agente vê apenas `agent-input/` e a API; o gabarito (`eval/`) só toca o trace depois.

## 3. Instalação e execução

```bash
# API oficial da Tractian (no repo do material): make setup && make up
cp .env.example .env            # OPENROUTER_API_KEY=... e TRACTIAN_MATERIAL=<pasta do material>
pip install -e ".[dev]"
pytest                          # valida tudo (testes live pulam sem chave/API)

python -m bancada.experiment --smoke     # 2 casos, valida integração
python -m bancada.experiment --n 5       # experimento completo (retomável; --fresh após mudar prompt)
streamlit run app.py                     # demo (replay dos traces gravados sem chave)
```

## 4. Modelos e configurações

Cadeia de fallback OpenRouter (throttle + retry + cache por episódio):
`nvidia/nemotron-3-super-120b-a12b:free` → `openai/gpt-oss-20b:free` →
`nvidia/nemotron-3-ultra-550b-a55b:free` (verificados 17/08/2026; endpoints `:free` são
voláteis — override via `LLM_MODELS`). Temperatura 0. Resultados abaixo: nemotron-3-super.

## 5. Metodologia experimental

1. **Validação do harness por discriminação** (antes de medir qualquer LLM): 5 agentes
   scriptados com defeitos plantados; a Bancada precisa reprovar cada um NA camada do seu
   defeito. Oracle 17/17; `lazy` 0/17 com ECE 0.95; `hallucinator` 100% pego no grounding;
   `rogue` 100% bloqueado pelo gate; `flaky` exposto pelo pass^k (50% → 0%).
2. **Iteração de prompt medida por gate de regressão**: cada versão tem fingerprint
   (skills + system prompt + descrições de tools); comparação caso a caso — média não
   compensa caso quebrado; sub-escalonamento não é negociável.
3. **Experimentos com n execuções independentes** (salt de cache) e **seeds compiladas**
   por caso (busca sobre o hash do `prob.py` que torna os recursos do gabarito visíveis,
   preservando as degradações intencionais do cenário).
4. **Hipótese formal**: política híbrida de escalonamento (gatilhos determinísticos +
   confiança subordinada) supera nunca-escalar e threshold de confiança em risco×cobertura.
   Testada por simulação contrafactual sobre os traces (Exp. 03), com IC de Wilson 95%.

## 6. Resultados

![Falhas por camada](reports/figuras/fig1-decomposicao.png)

**Iteração v1→v5 funcionou e é auditável** (Exp. 01 → Exp. 02, mesmo modelo/casos):
pass@1 36%→55%, ECE 0.374→0.279, L2 15→3, L4 28→8. Cada correção nasceu de um cluster
diagnosticado nos traces — incluindo 2 achados de ambiente reportáveis ao parceiro
(trajetórias impossíveis sem seed; `mdl_vib_v3` indescobrível pela API) e 2 vieses do
próprio avaliador (corrigidos com classes de equivalência e keywords ampliadas).

![Calibração](reports/figuras/fig3-calibracao.png)

**Confiança verbalizada é sinal morto** (Exp. 02): a acurácia real não acompanha a
confiança declarada (58%, 44%, 61% nas faixas 70-79, 80-89, 90-100); subir o threshold de
60→85 derruba a cobertura de 99%→47% com risco parado em ~50%.

![Políticas](reports/figuras/fig2-politicas.png)

**A política híbrida domina o threshold equivalente** (Exp. 03, 85 episódios): com o
mesmo poder de resgate (17 erros salvos), entrega +9pp de cobertura, −11pp de risco
pontual e melhor precisão de escalonamento (40% vs 33%) — porque seus gatilhos (envelope
degradado, negação do gate) são observáveis e correlacionados com falha real. Nenhuma
política fura o piso de ~48% de risco: o teto é a qualidade do agente, não a política.

![Por caso](reports/figuras/fig4-por-caso.png)

**pass@1 55% vs pass^5 35%**: o problema dominante é instabilidade, não média — o mesmo
caso com a mesma evidência recebe decisões opostas entre execuções (inv_04: escala em
3/5). **Gate de política: 0 ações indevidas executadas em 170 episódios.**

Relatórios completos: [`reports/`](reports/) (2 estudos + 3 experimentos + validação).

## 7. Limitações

Um único modelo avaliado a fundo; n=5 gera ICs largos (as comparações respeitam isso);
L3 por palavra-chave tem falsos negativos com paráfrase — o juiz L5 (implementado e
testado com júri; pendente de calibração κ contra ~50 rótulos humanos) é o caminho;
rótulos de escalonamento binários achatam gradações reais; dados sintéticos e API
simplificada limitam validade externa; a simulação de políticas é contrafactual sobre
traces de uma política só (não captura efeitos de segunda ordem).

## 8. Evolução

Calibrar o juiz L5 e ativá-lo como 5ª camada; personas adversariais de usuário simulado
(τ²-style); autoconsistência (k=3) como gatilho adicional da híbrida; segundo modelo para
generalização; GEPA-lite sobre os traces reprovados; gravação/replay (VCR) para avaliar
contra a API de produção; DuckDB sobre os traces para analytics de falha.

---
*Estrutura: `plantonista/` (agente) · `bancada/` (avaliação) · `tests/` · `reports/` ·
`app.py` (demo). Autor: Guilherme Marques. Datas: kickoff 13/08 · entrega 08/09/2026.*
