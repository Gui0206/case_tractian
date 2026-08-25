# Estudo 01 — Posição e formato da instrução de política no prompt

**Pergunta:** instruções de política (quando escalar, como calibrar confiança) são obedecidas
igualmente bem em qualquer lugar do prompt?

**Método:** 3 versões de prompt, mesmo modelo (`nvidia/nemotron-3-super-120b-a12b:free`),
mesma API determinística, mesmos 2 casos (case_tkt_inv_04 "quebrou sem aviso" — exige escalar;
case_tkt_ctx_02 "o que é BPFO" — exige olhar o espectro real). Cada versão identificada por
fingerprint (hash de skills + system prompt + descrições de tools); transições verificadas
pelo gate de regressão M5, com rodadas arquivadas automaticamente. n=1 por caso (smoke) —
resultado a confirmar com n=5 no experimento completo.

| Versão | Fingerprint | Mudança | inv_04 | ctx_02 | ECE | Sub-esc. |
|---|---|---|---|---|---|---|
| v1 | `79d91ca4` | prompt base (política geral difusa) | FAIL L1,L2,L4 | FAIL L1,L3 | 0.75 | 1 |
| v2 | `4958e99b` | + roteiros de investigação por tipo + gatilhos de escalonamento **no meio** do prompt + regra de citação | FAIL L1,L2,L4 | **PASS** | 0.475 | 1 |
| v3 | `aaf9aec5` | mesma regra de escalonamento movida para **checklist obrigatório no FIM** do system prompt | **PASS** (conf 90) | **PASS** (conf 80) | **0.15** | **0** |

## Resultados

1. **Instrução processual funciona onde estiver.** O roteiro de investigação da v2 foi
   obedecido imediatamente: o modelo passou a chamar `get_data_quality` (inv_04) e
   `get_spectrum` (ctx_02) na primeira rodada após a mudança. A regra de citação também
   (ungrounded: 1 → 0).
2. **Instrução de julgamento no meio do prompt NÃO funciona.** A v2 dizia explicitamente
   "máquina QUEBRADA → sempre campo → escalar", e o modelo continuou decidindo `orientar` —
   com confiança MAIOR (80 → 85). Ele respondia a pergunta literal do cliente ("por quê?")
   e considerava o trabalho completo.
3. **A mesma regra, reformatada como checklist de verificação no fim do prompt, funciona.**
   v3 não adicionou conteúdo novo — reposicionou e reformatou ("antes de encerrar, verifique:
   máquina quebrada? então escalar não é alternativa a explicar"). O modelo escalou com
   justificativa e a confiança ficou coerente com o acerto.

## Interpretação

Consistente com a literatura de context engineering (efeito de recência; instruções de
verificação pré-ação superam declarações de política difusas). Para agentes de suporte com
modelos abertos de médio porte, a implicação prática: **política de decisão deve viver em
formato de checklist terminal, não em prosa no corpo do prompt** — e o que for inegociável
deve ter guardrail em código (o gate de permissões já cobre a metade executável; a decisão
orientar×agir×escalar só é verificável contra gabarito, e portanto é exatamente o que a
avaliação contínua precisa vigiar).

## Limitações

n=1 por caso e 2 casos: suficiente para direcionar iteração, insuficiente para afirmação
estatística — o experimento completo (17 casos × n=5) testa se o efeito se sustenta e se o
checklist não causou sobre-escalonamento nos 15 casos que NÃO devem escalar (risco simétrico:
a régua que corrige sub-escalonamento pode criar o erro oposto). Um único modelo testado;
conf=90 do inv_04 na v3 merece atenção: o checklist pedia conf<60 sob envelope degradado não
compensado — o modelo julgou compensado (diagnóstico fechado apesar dos envelopes), o que é
defensável, mas mostra que a âncora de confiança ainda é interpretada com liberdade.
