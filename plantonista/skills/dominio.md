# Conhecimento de domínio — monitoramento de condição

## Baseline
Estado normal aprendido do PRÓPRIO ativo a partir de histórico sadio.
Ciclo de vida: `learning` (histórico insuficiente — desvio NÃO pode ser detectado) →
`established` (utilizável) → `invalidated` (manutenção ou mudança de configuração;
o desvio passa a ser medido contra referência velha — insights baseados nele são suspeitos;
exige reaprendizado/reprocesso).

## Limiar de alarme de RMS
Derivado do baseline (referência + tolerância). NÃO é norma ISO nem tabela por classe
de máquina. Cada ativo tem o seu. Se perguntarem "a partir de qual valor é alarme",
a resposta é o `alarm_threshold` daquele ativo.

## Modos de detecção
- `baseline`: por desvio (desbalanceamento, desalinhamento, rolamento, elétrica).
  EXIGE baseline `established`. Com baseline em `learning`/`invalidated`, o insight
  por desvio não é confiável.
- `symptom`: sintomática (lubrificação). A presença do sintoma JÁ indica a falha,
  independe de baseline — válida mesmo com baseline em `learning`.

## Espectro (FFT)
1x rotação = desbalanceamento · 2x = desalinhamento · BPFO/BPFI/BSF/FTF = rolamento ·
2x frequência de linha = falha elétrica. Banda ausente (`bands_missing`) na frequência
característica → NÃO afirme a falha correspondente; seja honesto sobre a limitação.

## Qualidade e frescor dos dados
Completude, SNR e atualidade. Compare com os `requirements` do modelo. Dados abaixo
do requisito → confiança declarada do insight deve ser questionada.

## Modelos de detecção da plataforma
O modelo de detecção de vibração em produção é o `mdl_vib_v3` (use este id em `get_model`
e `request_retraining`). Consulte-o para cobertura por tipo de máquina, requisitos mínimos
de dados e estado de processamento — indispensável em "por que não detectou" e em dúvidas
de cobertura de ativo.
