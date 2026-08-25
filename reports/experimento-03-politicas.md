# Experimento 03 — Comparação de políticas de escalonamento
**Hipótese testada** (formulada no design): *política híbrida (gatilhos determinísticos +
confiança subordinada) atinge melhor trade-off risco×cobertura que (A) confiar na decisão
do agente e (B) threshold de confiança verbalizada.*

**Método:** simulação contrafactual sobre os 85 episódios reais do Experimento 02
(nvidia/nemotron-3-super-120b, prompt v4, seeds compiladas, runs independentes). Cada
política decide por episódio: atender ou escalar. Gatilhos da híbrida: envelope essencial
`unavailable/conflict`, negação do gate, decisão do agente, orçamento estourado, conf<40.
IC de Wilson 95%.

| política | cobertura [IC95] | risco atendidos [IC95] | erros entregues | resgates | precisão do escalonamento | sobre-esc | sub-esc |
|---|---|---|---|---|---|---|---|
| policy_never | 91% [0.825, 0.952] | 48% [0.373, 0.59] | 37/77 | 0 | 0% (0/8) | 0 | 2 |
| conf<60 | 89% [0.811, 0.943] | 49% [0.378, 0.597] | 37/76 | 0 | 0% (0/9) | 1 | 2 |
| conf<75 | 67% [0.565, 0.761] | 54% [0.416, 0.666] | 31/57 | 6 | 21% (6/28) | 14 | 2 |
| conf<85 | 40% [0.302, 0.506] | 59% [0.422, 0.736] | 20/34 | 17 | 33% (17/51) | 26 | 1 |
| hybrid(t=40) | 49% [0.39, 0.598] | 48% [0.334, 0.623] | 20/42 | 17 | 40% (17/43) | 18 | 2 |

## Leitura dos resultados

1. **A híbrida domina o threshold agressivo (conf<85) em todos os eixos**: mesmos 17 erros
   resgatados, com +9pp de cobertura (49% vs 40%), risco pontual menor (48% vs 59%) e 8
   sobre-escalonamentos a menos. A precisão do escalonamento da híbrida (40%) supera a do
   threshold (33%): quando ela manda para humano, é mais provável que houvesse erro mesmo.
2. **Thresholds de confiança compram resgate quase só com desperdício**: de conf<60 para
   conf<75, 6 resgates custam 14 sobre-escalonamentos; o risco entre atendidos SOBE
   (49%→54%→59%) conforme o threshold aperta — confirmação, agora em política simulada,
   de que a confiança verbalizada deste modelo não separa acerto de erro (Exp. 02).
3. **O teto é do agente, não da política**: nenhuma política leva o risco abaixo de ~48%,
   porque escalonamento troca cobertura por resgate — não conserta resposta errada. Com o
   agente a ~55% de acerto, a política ótima administra o dano; reduzir o risco de verdade
   exige melhorar o agente (ou juiz L5 barrando respostas ruins antes da entrega).
4. **Honestidade estatística**: os ICs de risco se sobrepõem amplamente (n=85, e apenas
   34-77 atendidos por política); a dominância da híbrida sobre conf<85 é consistente em
   todos os eixos pontuais, mas o experimento definitivo pede n maior. O rótulo binário
   should_escalate também limita: casos "agir" mal-executados contam como erro entregue
   mesmo quando a ação na plataforma foi correta e só a comunicação falhou.

## Veredito sobre a hipótese

**Sustentada nos dados disponíveis, com a ressalva dos ICs**: a híbrida é Pareto-superior
ao threshold de confiança equivalente em poder de resgate, e a base de sua vantagem é
estrutural — seus gatilhos (envelope degradado, negação de gate) são *observáveis e
correlacionados com falha real*, enquanto a confiança verbalizada demonstrou correlação
nula com acerto. Recomendação para a Tractian: política de escalonamento deve ser composta
de sinais verificáveis do trace; confiança declarada, no máximo, como rede de segurança
inferior (t=40), nunca como critério principal.
