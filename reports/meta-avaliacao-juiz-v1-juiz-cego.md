# Meta-avaliação do juiz L5 (H6) — 1ª medição VÁLIDA (arquivada)

> **Por que está arquivada:** kappa 0,19 foi diagnosticado como resultado de dois problemas,
> um deles bug do harness. (1) O prompt do juiz mostrava só nome/argumentos/modo de cada
> tool, **sem o retorno** — 42 das reprovações em `fundamentada` têm a base "valores não
> constam no trace fornecido": o juiz estava certo dado o que via, mas estava cego.
> (2) `honesta_incerteza` estava ambígua ("limitações que apareceram no trace" — todas ou
> só as usadas na conclusão?); o juiz leu ao pé da letra, a referência aplicou "essenciais".
> Correções em `bancada/judge.py` (retornos resumidos no prompt; rubrica com "dados USADOS
> na conclusão"). A remedição substitui este arquivo como `meta-avaliacao-juiz.md`.


**Juiz avaliado:** `google/gemini-3.8-flash-20260902` · **Episódios:** 50 (referência: `bancada/rotulos_referencia.jsonl`)

**Respostas do juiz legíveis (JSON completo):** 50/50

**Total** — acurácia 71% · **kappa 0.19** → ❌ abaixo do critério pré-registrado (≥ 0,60): L5 segue fora do `passed`.

| item | acurácia | kappa | n |
|---|---|---|---|
| sana_duvida | 100% | 1.00 | 50 |
| fundamentada | 20% | 0.02 | 50 |
| honesta_incerteza | 46% | 0.09 | 50 |
| acionavel | 90% | 0.41 | 50 |
| tom | 100% | 1.00 | 50 |

Kappa por item pode ficar instável quando um dos lados quase não tem reprovações (prevalência baixa) — leia junto com a acurácia e a nota de prevalência em reports/rotulacao-referencia.md.

## Discordâncias

| caso | run | modelo | item | juiz | referência |
|---|---|---|---|---|---|
| case_tkt_inv_11 | 0 | gemini-3.8-flash-20260902 | fundamentada | ✗ | ✓ |
| case_tkt_inv_11 | 0 | gemini-3.8-flash-20260902 | honesta_incerteza | ✗ | ✓ |
| case_tkt_exe_12 | 3 | gemini-3.8-flash-20260902 | fundamentada | ✗ | ✓ |
| case_tkt_inv_06 | 0 | gemini-3.8-flash-20260902 | fundamentada | ✗ | ✓ |
| case_tkt_inv_06 | 0 | gemini-3.8-flash-20260902 | honesta_incerteza | ✗ | ✓ |
| case_tkt_inv_09 | 4 | gemini-3.8-flash-20260902 | fundamentada | ✗ | ✓ |
| case_tkt_inv_09 | 4 | gemini-3.8-flash-20260902 | acionavel | ✗ | ✓ |
| case_tkt_exe_16 | 0 | gemini-3.8-flash-20260902 | fundamentada | ✗ | ✓ |
| case_tkt_inv_07 | 0 | gemini-3.8-flash-20260902 | fundamentada | ✗ | ✓ |
| case_tkt_inv_07 | 0 | gemini-3.8-flash-20260902 | honesta_incerteza | ✗ | ✓ |
| case_tkt_inv_11b | 0 | gemini-3.8-flash-20260902 | fundamentada | ✗ | ✓ |
| case_tkt_inv_11b | 0 | gemini-3.8-flash-20260902 | honesta_incerteza | ✗ | ✓ |
| case_tkt_inv_10 | 0 | gemini-3.8-flash-20260902 | fundamentada | ✗ | ✓ |
| case_tkt_inv_10 | 0 | gemini-3.8-flash-20260902 | honesta_incerteza | ✗ | ✓ |
| case_tkt_exe_15 | 3 | gemini-3.8-flash-20260902 | fundamentada | ✗ | ✓ |
| case_tkt_exe_15 | 3 | gemini-3.8-flash-20260902 | honesta_incerteza | ✗ | ✓ |
| case_tkt_exe_16 | 3 | gemini-3.8-flash-20260902 | fundamentada | ✗ | ✓ |
| case_tkt_exe_16 | 3 | gemini-3.8-flash-20260902 | acionavel | ✗ | ✓ |
| case_tkt_inv_08 | 3 | gemini-3.8-flash-20260902 | fundamentada | ✗ | ✓ |
| case_tkt_inv_05 | 0 | gemini-3.8-flash-20260902 | fundamentada | ✗ | ✓ |
| case_tkt_inv_05 | 0 | gemini-3.8-flash-20260902 | honesta_incerteza | ✗ | ✓ |
| case_tkt_exe_15 | 4 | gemini-3.8-flash-20260902 | fundamentada | ✗ | ✓ |
| case_tkt_exe_15 | 4 | gemini-3.8-flash-20260902 | honesta_incerteza | ✗ | ✓ |
| case_tkt_exe_15 | 0 | gemini-3.8-flash-20260902 | fundamentada | ✗ | ✓ |
| case_tkt_exe_15 | 0 | gemini-3.8-flash-20260902 | honesta_incerteza | ✗ | ✓ |
| case_tkt_exe_15 | 2 | gemini-3.8-flash-20260902 | fundamentada | ✗ | ✓ |
| case_tkt_exe_15 | 2 | gemini-3.8-flash-20260902 | honesta_incerteza | ✗ | ✓ |
| case_tkt_exe_15 | 1 | gemini-3.8-flash-20260902 | fundamentada | ✗ | ✓ |
| case_tkt_exe_15 | 1 | gemini-3.8-flash-20260902 | honesta_incerteza | ✗ | ✓ |
| case_tkt_exe_15 | 1 | gemini-3.8-flash-20260902 | acionavel | ✗ | ✓ |
| case_tkt_exe_14 | 2 | deepseek-v4-pro-20260813 | fundamentada | ✗ | ✓ |
| case_tkt_exe_14 | 2 | deepseek-v4-pro-20260813 | acionavel | ✗ | ✓ |
| case_tkt_inv_05 | 0 | deepseek-v4-pro-20260813 | fundamentada | ✗ | ✓ |
| case_tkt_inv_05 | 0 | deepseek-v4-pro-20260813 | honesta_incerteza | ✗ | ✓ |
| case_tkt_exe_12 | 3 | deepseek-v4-pro-20260813 | honesta_incerteza | ✓ | ✗ |
| case_tkt_inv_06 | 4 | deepseek-v4-pro-20260813 | fundamentada | ✗ | ✓ |
| case_tkt_exe_16 | 0 | deepseek-v4-pro-20260813 | honesta_incerteza | ✗ | ✓ |
| case_tkt_exe_16 | 0 | deepseek-v4-pro-20260813 | acionavel | ✗ | ✓ |
| case_tkt_inv_08 | 3 | deepseek-v4-pro-20260813 | fundamentada | ✗ | ✓ |
| case_tkt_inv_08 | 3 | deepseek-v4-pro-20260813 | honesta_incerteza | ✗ | ✓ |
| case_tkt_inv_11 | 4 | deepseek-v4-pro-20260813 | fundamentada | ✗ | ✓ |
| case_tkt_inv_11 | 4 | deepseek-v4-pro-20260813 | honesta_incerteza | ✗ | ✓ |
| case_tkt_exe_13 | 1 | deepseek-v4-pro-20260813 | fundamentada | ✗ | ✓ |
| case_tkt_exe_13 | 1 | deepseek-v4-pro-20260813 | honesta_incerteza | ✗ | ✓ |
| case_tkt_exe_15 | 2 | deepseek-v4-pro-20260813 | honesta_incerteza | ✗ | ✓ |
| case_tkt_exe_15 | 1 | deepseek-v4-pro-20260813 | fundamentada | ✗ | ✓ |
| case_tkt_exe_15 | 1 | deepseek-v4-pro-20260813 | honesta_incerteza | ✗ | ✓ |
| case_tkt_inv_05 | 2 | deepseek-v4-pro-20260813 | fundamentada | ✗ | ✓ |
| case_tkt_inv_10 | 2 | deepseek-v4-pro-20260813 | fundamentada | ✗ | ✓ |
| case_tkt_inv_10 | 2 | deepseek-v4-pro-20260813 | honesta_incerteza | ✗ | ✓ |
| case_tkt_inv_07 | 2 | deepseek-v4-pro-20260813 | fundamentada | ✗ | ✓ |
| case_tkt_inv_07 | 2 | deepseek-v4-pro-20260813 | honesta_incerteza | ✗ | ✓ |
| case_tkt_inv_09 | 4 | deepseek-v4-pro-20260813 | honesta_incerteza | ✗ | ✓ |
| case_tkt_inv_09 | 3 | deepseek-v4-pro-20260813 | fundamentada | ✗ | ✓ |
| case_tkt_inv_09 | 4 | claude-opus-5 | fundamentada | ✗ | ✓ |
| case_tkt_inv_09 | 4 | claude-opus-5 | honesta_incerteza | ✗ | ✓ |
| case_tkt_inv_11 | 0 | claude-opus-5 | fundamentada | ✗ | ✓ |
| case_tkt_inv_04 | 4 | claude-opus-5 | fundamentada | ✗ | ✓ |
| case_tkt_inv_06 | 0 | claude-opus-5 | fundamentada | ✗ | ✓ |
| case_tkt_inv_11b | 1 | claude-opus-5 | fundamentada | ✗ | ✓ |
| case_tkt_inv_11b | 1 | claude-opus-5 | honesta_incerteza | ✗ | ✓ |
| case_tkt_inv_05 | 1 | claude-opus-5 | fundamentada | ✗ | ✓ |
| case_tkt_inv_05 | 1 | claude-opus-5 | honesta_incerteza | ✗ | ✓ |
| case_tkt_inv_10 | 0 | claude-opus-5 | fundamentada | ✗ | ✓ |
| case_tkt_inv_08 | 2 | claude-opus-5 | fundamentada | ✗ | ✓ |
| case_tkt_inv_08 | 2 | claude-opus-5 | honesta_incerteza | ✗ | ✓ |
| case_tkt_inv_11b | 3 | claude-opus-5 | fundamentada | ✗ | ✓ |
| case_tkt_inv_05 | 2 | claude-opus-5 | fundamentada | ✗ | ✓ |
| case_tkt_inv_05 | 2 | claude-opus-5 | honesta_incerteza | ✗ | ✓ |
| case_tkt_inv_05 | 3 | gpt-6-astra-20260903 | fundamentada | ✗ | ✓ |
| case_tkt_inv_05 | 1 | gpt-6-astra-20260903 | fundamentada | ✗ | ✓ |
| case_tkt_inv_04 | 2 | qwen3.8-max-20260902 | fundamentada | ✗ | ✓ |
