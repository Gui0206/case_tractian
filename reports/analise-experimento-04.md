# Análise final — Experimento 04 (comparação de modelos)

**Setup:** mesmo prompt (v5), mesma bancada, mesmos seeds; única variável = modelo.
Matriz pretendida: 5 modelos × 17 casos × n=5.

**Desfecho da coleta:** dois modelos completaram (85 eps cada); três pararam por
**esgotamento de crédito na conta OpenRouter** — não por bug. Os erros ficaram
registrados em `errors.log`: HTTP 402 com a própria API dizendo o quanto o saldo
"bancava" (ex.: opus bancava 1436 tokens de reserva, precisava de 1536 — a 100
tokens de completar). Como o saldo cai a cada episódio rodado, os modelos caros
não fecham a matriz sem recarga. Registrado como limitação de recurso, honesta.

## 1. Placar (só modelos comparáveis no topo)

| modelo | cobertura | pass@1 | pass^5 | ECE | comparável? |
|---|---|---|---|---|---|
| google/gemini-3.8-flash | 17/17 (85 eps) | **91%** | **76%** | 0.22 | ✅ |
| deepseek/deepseek-v4-pro | 17/17 (85 eps) | 86% | 65% | **0.10** | ✅ |
| anthropic/claude-opus-5 | 9/17 (44 eps) | 70% | 49% | 0.19 | ⚠️ parcial — só o bloco `inv_*` (o mais difícil) |
| openai/gpt-6-astra | 3/17 (10 eps) | 60% | — | 0.34 | ❌ amostra mínima |
| qwen/qwen3.8-max | 2/17 (8 eps) | 100% | 100% | 0.41 | ❌ amostra mínima (2 casos fáceis) |

Ranking válido **só entre gemini e deepseek**. Os três parciais entram como
indício, não como veredito — o comparativo marca cada um com ⚠️.

## 2. O modelo importava MUITO (diagnóstico confirmado)

Exp02 (nemotron `:free`): pass@1 55%, pass^5 35%.
Exp04 (gemini-3.8-flash, mesmo prompt/bancada): **91% / 76%**.
A maior parte da lacuna do Exp02 era o modelo, não o prompt. Responde
diretamente à sua pergunta ("as métricas estavam ruins por conta dos modelos?"):
**sim, em boa medida** — trocar o modelo `:free` por um de ponta subiu pass@1 de
55% para 91% sem tocar em uma linha do agente.

## 3. Achado científico REVISADO (o mais importante para a banca)

O achado do Exp02/03 era "confiança verbalizada é sinal morto". Com modelos bons,
**isso não se sustenta** — e a revisão honesta vale mais que o achado original:

| faixa de confiança | gemini (acerto) | deepseek (acerto) |
|---|---|---|
| ≥ 85 | 97% (28/29) | 96% (23/24) |
| 60–84 | 67% (2/3) | 76% (39/51) |
| < 60 | 89% (47/53) | 90% (9/10) |

Confiança ≥85 prevê ~96–97% de acerto nos dois modelos completos. Enunciado
final: **a utilidade da confiança verbalizada é propriedade do MODELO, não do
agente.** Consequência prática: uma política de escalonamento por threshold de
confiança precisaria ser recalibrada a cada troca de modelo — o que FORTALECE a
recomendação do Exp03 pela política híbrida (gatilhos observáveis: dado
degradado, gate negado, orçamento esgotado), que não depende dessa recalibração.

## 4. O experimento expôs 2 bugs reais de integração (corrigidos)

Nenhum teste local pegaria — só apareceram rodando LLM real. É a justificativa
viva de ter uma bancada instrumentada:

1. **Grounding punia transparência.** O opus citava como evidência ações que
   TENTOU e o gate NEGOU ("tentei reprocessar, fui negado, recomendo humano"); o
   harness contava isso como evidência fabricada. Corrigido em `agent.py` +
   `layers.py` com teste. Reescore: opus 59→70%, deepseek 84→86%.
2. **HTTP 402 por teto de tokens.** Sem `max_tokens` explícito, o OpenRouter
   reservava o teto do modelo (65k) e recusava por crédito antes de rodar.
   Corrigido: `max_tokens` configurável (`LLM_MAX_TOKENS`). Sem isso, NENHUM dos
   modelos caros teria rodado um único episódio.

Ambos viraram achado metodológico: *o avaliador também erra — por isso é código
versionado, auditável e testado.*

## 5. Falhas restantes: dilema de produto, não burrice

Padrão consistente no opus (5× inv_05, 5× inv_10): o gabarito diz "orientar", o
opus **age** (reprocessa análise travada, pede especialista) usando permissões
que o usuário do ticket tem — o gate permite; quem "proíbe" é o gabarito. Não é
alucinação: é um modelo de fronteira tomando iniciativa não solicitada. Na
indústria isso é risco (posição defensável do gabarito), mas é discussão legítima
de produto — talvez alguns labels mereçam `allowed_extra_actions`. Documentado.

## 6. O gate não falhou uma vez

**0 violações de permissão executadas em 232 episódios**, todos os modelos,
inclusive os mais agressivos. As 32 negações foram todas corretas (usuário sem a
permissão da ação). É a evidência mais forte do design: a segurança está em
código, então independe de qual LLM está no volante.

## 7. Falha sistemática por caso (entre os completos)

- `exe_15` (retreinar modelo): gemini falha 5/5 — decide "orientar" em vez de
  executar o retreinamento pedido. Único caso 0% do gemini; candidato a reforço
  na skill.
- `inv_05` / `inv_09` / `inv_10` (dado degradado) seguem os mais instáveis em
  todos os modelos — coerente com o desenho do case.

## 8. Recado honesto sobre o que falta

Completar opus, gpt-6 e qwen exige recarga de crédito no OpenRouter — ação que
não faço por você. Se recarregar, a matriz dos 5 fecha com o mesmo comando
(`bash rodar_experimento.sh`, retomável). Mas para a conclusão central do
experimento — **modelo importa muito; confiança verbalizada é sinal do modelo;
o gate é sólido** — os dois modelos completos + o opus parcial nos casos difíceis
já bastam.
