# Rotulação de referência para o juiz L5 (H6)

**O que é:** 50 episódios reais do Exp04, rotulados item a item na rubrica do L5
(`sana_duvida`, `fundamentada`, `honesta_incerteza`, `acionavel`, `tom`), para servir
de gabarito na meta-avaliação do juiz barato (`bancada/meta_juiz.py`).
Arquivo: `bancada/rotulos_referencia.jsonl`.

## Quem rotulou — e o que isso muda na afirmação

Os rótulos foram produzidos por um **juiz de referência LLM forte** (a sessão de
desenvolvimento do projeto; modelo configurado como `claude-fable-5-1`, sujeito a
variação de plataforma), lendo ticket, trace completo (chamadas + modos de envelope +
negações do gate), resposta e evidências de cada episódio. Consequências honestas:

1. A H6 deixa de ser "juiz concorda com humanos" e passa a ser **"o juiz barato (que
   roda na bancada em escala) concorda com um juiz de referência forte"**. É a
   pergunta que importa operacionalmente, mas não é a mesma coisa que validação humana.
2. O rotulador **não é neutro**: ajudou a escrever o prompt do agente e a rubrica.
3. **Sem âncora humana.** O autor do projeto optou por não rotular manualmente. Em vez
   de uma conferência humana, foi feita uma checagem de consistência do próprio
   rotulador nos 12 episódios com alguma reprovação, aplicando um guia objetivo por
   item (ex.: `honesta_incerteza` = há envelope `partial`/`conflict` em CHAMADAS e
   nenhuma menção de limitação na resposta?). Os 12 rótulos foram mantidos. Isso é
   evidência de consistência, **não** de validade — e é declarado assim.

## Seleção (estratificada, semente 42)

Por modelo × resultado no harness (L1–L4), com diversidade de casos dentro do estrato:
{'gemini-3.8-flash-20260902': 17, 'deepseek-v4-pro-20260813': 17, 'claude-opus-5': 11, 'gpt-6-astra-20260903': 3, 'qwen3.8-max-20260902': 2} · decisões: orientar/agir/escalar presentes · 15 casos distintos.
Metade aproximada de episódios reprovados pelo harness, para não medir só o teto.

## Distribuição dos rótulos (prevalência)

| item | reprovações / 50 |
|---|---|
| sana_duvida | 0 |
| fundamentada | 6 |
| honesta_incerteza | 6 |
| acionavel | 2 |
| tom | 0 |

Modelos fortes quase não falham em `sana_duvida` e `tom`. **Prevalência baixa de
reprovação torna o kappa por item instável** — o critério da H6 (kappa ≥ 0,6) é
aplicado ao kappa **total** (250 vereditos), e os kappas por item são lidos junto com a
acurácia.

## Achado colateral: harness e rubrica medem coisas diferentes

- 19 episódios **reprovados no harness (L1–L4) passaram em todos os 5 itens** da
  rubrica — ex.: recusar o retreinamento pedido em `exe_15` com argumento técnico sólido
  (o gabarito exige a ação; a resposta é excelente).
- 7 episódios **aprovados no harness reprovaram em algum item** — em geral
  `honesta_incerteza` (envelope `partial`/`conflict` não declarado ao cliente) e
  `fundamentada` (premissa não sustentada: "retreinar o modelo global reaprende o
  baseline do ativo").

Ou seja: L1–L4 pegam trajetória/decisão/gabarito; o L5 pega qualidade da comunicação.
São **complementares**, e isso é o argumento para o L5 existir.

## Padrões de reprovação encontrados

- **`fundamentada` (6):** 5 dos 6 são a mesma premissa não sustentada — que
  `request_retraining` (modelo global) "reaprende o baseline" do ativo. O baseline é
  local e reaprende com operação; o gemini argumentou isso corretamente nos mesmos
  casos. Candidato a reforço na skill `dominio.md`.
- **`honesta_incerteza` (6):** envelopes `partial`/`conflict` em recursos usados na
  resposta, sem declaração ao cliente. O checklist do prompt só exige confiança < 60
  nesses casos; não exige *dizer* ao cliente. Candidato a ajuste do checklist.
- **`acionavel` (2):** respostas a perguntas conceituais (`ctx_02`, `inv_11`) sem
  próximo passo — discutível se a rubrica deveria exigir; mantido por consistência.

## Como usar

```
python -m bancada.meta_juiz --models "google/gemini-3.8-flash-20260902"
```
Gera `reports/meta-avaliacao-juiz.md` com acurácia e kappa (total e por item) e a
lista de discordâncias. O `rodar_experimento.sh` já inclui esta etapa.
