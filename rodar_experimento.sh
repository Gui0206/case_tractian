#!/usr/bin/env bash
# Roda o Experimento 04 (comparação de modelos) de ponta a ponta com UM comando.
#
#   bash rodar_experimento.sh            # matriz padrão, n=5
#   bash rodar_experimento.sh --n 3      # qualquer flag extra vai para o exp_modelos
#
# O que ele faz sozinho:
#   1. garante a API industrial da Tractian no ar (localhost:8000);
#   2. limpa a variável de ambiente que atrapalhava a chave;
#   3. roda o experimento (retomável — pode interromper e rodar de novo);
#   4. regenera o comparativo e as figuras.
set -euo pipefail
cd "$(dirname "$0")"

# --- caminho do material da Tractian (lido do .env) ---
MATERIAL=$(grep -E '^TRACTIAN_MATERIAL=' .env 2>/dev/null | cut -d= -f2- || true)
MATERIAL=${MATERIAL:-"$HOME/Desktop/inteli-tractian-project"}

echo "→ [1/3] Subindo a API industrial da Tractian…"
if curl -s -m 3 -o /dev/null http://localhost:8000/companies/comp_forja_br 2>/dev/null; then
  echo "  API já estava no ar."
else
  ( cd "$MATERIAL" && make up >/dev/null 2>&1 ) || {
    echo "  make up falhou — tentando 'make deps && make up'…"
    ( cd "$MATERIAL" && make deps >/dev/null 2>&1 && make up >/dev/null 2>&1 )
  }
  for i in $(seq 1 15); do
    curl -s -m 2 -o /dev/null http://localhost:8000/companies/comp_forja_br 2>/dev/null && break
    sleep 1
  done
  if curl -s -m 3 -o /dev/null http://localhost:8000/companies/comp_forja_br 2>/dev/null; then
    echo "  API no ar."
  else
    echo "  ✗ Não consegui subir a API. Rode manualmente:  cd $MATERIAL && make up"
    exit 1
  fi
fi

echo "→ [2/5] Casos ADVERSARIAIS no gemini-flash (~US$ 0,40)…"
unset OPENROUTER_API_KEY
if [ -f traces/adversarial/relatorio.md ]; then
  echo "  já completo (traces/adversarial) — pulando; o prompt mudou depois dessa rodada, então ela fica como está."
else
  python -m bancada.experiment --adversarial --n 5 \
    --models "google/gemini-3.8-flash-20260902" || echo "  (adversarial incompleto — retomável)"
fi

echo "→ [3/5] Meta-avaliação do juiz L5 (H6), gemini-flash × 50 rótulos de referência (~US$ 0,30)…"
python -m bancada.meta_juiz --models "google/gemini-3.8-flash-20260902" \
  || echo "  (meta-avaliação incompleta — retomável)"

echo "→ [4/6] H5 — 2ª iteração (skill v2: reprocesso após manutenção), gemini-flash, 17 casos × n=5 (~US$ 2,50)…"
echo "     (a 1ª iteração, traces/exp05-h5, fica intacta: REFUTADA, ver reports/analise-experimento-05.md)"
if [ -f traces/exp05-h5-v2/relatorio.md ] && [ "$(wc -l < traces/exp05-h5-v2/traces.jsonl)" -ge 85 ]; then
  echo "  já completa (85/85) — pulando; regra do protocolo: duas medições e para."
else
  python -m bancada.experiment --n 5 --out traces/exp05-h5-v2 \
    --models "google/gemini-3.8-flash-20260902" || echo "  (H5 v2 incompleta — retomável)"
fi
echo "→ [4b/6] Gate de regressão H5 v2: exp04-gemini (baseline) × exp05-h5-v2 (candidato)…"
python -m bancada.gate \
  --baseline traces/exp04-google-gemini-3-8-flash-20260902/traces.jsonl \
  --candidate traces/exp05-h5-v2/traces.jsonl --focus case_tkt_exe_15 --focus-min 3 \
  --report reports/experimento-05-h5-v2.md || echo "  (H5 v2: veredito REFUTADA ou rodada incompleta — veja reports/experimento-05-h5-v2.md)"

echo "→ [5/6] Matriz de modelos (CARA: opus ≈ US$ 1,12/episódio). Pule com: SEM_MATRIZ=1 bash rodar_experimento.sh"
if [ -z "${SEM_MATRIZ:-}" ]; then
  python -m bancada.exp_modelos --parallel 1 "$@"
else
  echo "  pulada (SEM_MATRIZ=1); só regenerando o comparativo…"
  python -m bancada.exp_modelos --compare-only
fi

echo "→ [6/6] Comparativo pronto."
echo "  reports/experimento-04-modelos.md"
echo "  reports/figuras/exp04-*.png"
echo "  traces/adversarial/relatorio.md   (injeção de instrução)"
echo "  reports/meta-avaliacao-juiz.md    (kappa do juiz L5)"
echo "  reports/experimento-05-h5-v2.md   (gate de regressão da H5, 2ª iteração)"
echo ""
echo "Terminou. Etapas incompletas são retomáveis: rode de novo."
