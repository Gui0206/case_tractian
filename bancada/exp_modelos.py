"""Experimento 04 — comparação de MODELOS (mesmo prompt, mesma bancada).

Roda a matriz completa (17 casos × n runs) para cada modelo, em diretórios
separados (traces/exp04-<modelo>/), e gera um comparativo único com todas as
métricas + figuras.

Uso (a chave OPENROUTER_API_KEY vem do .env):

    python -m bancada.exp_modelos                      # matriz padrão de modelos
    python -m bancada.exp_modelos --n 3 --parallel 4
    python -m bancada.exp_modelos --models "anthropic/claude-opus-5,qwen/qwen3.8-max-20260902"
    python -m bancada.exp_modelos --compare-only       # só reagrega o que já foi rodado

Propriedades (herdadas do experiment.py, que este módulo chama por modelo):
- retomável: interrompeu, roda de novo e continua de onde parou;
- cada modelo roda como cadeia de UM modelo só (sem fallback) — atribuição limpa;
- cache de LLM por diretório: repetir a comparação não gasta chamadas.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

# Matriz padrão: verificada na lista de modelos com tool calling do OpenRouter
# em 05/09/2026. Diversa de propósito: 2 proprietários fortes, 1 rápido/barato,
# 2 open-weight de pontas de preço diferentes.
DEFAULT_MATRIX = [
    "anthropic/claude-opus-5",
    "openai/gpt-6-astra-20260903",
    "google/gemini-3.8-flash-20260902",
    "deepseek/deepseek-v4-pro-20260813",
    "qwen/qwen3.8-max-20260902",
]

ROOT = Path(__file__).parent.parent


def slug(model: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", model.lower()).strip("-")


def out_dir_for(model: str, base: Path) -> Path:
    return base / f"exp04-{slug(model)}"


# ---------------------------------------------------------------------------
# Execução por modelo (delegada ao experiment.py — um único caminho de código)
# ---------------------------------------------------------------------------
def run_all(models: list[str], n: int, parallel: int, base: Path,
            cases: str = "", fresh: bool = False) -> dict[str, int]:
    from . import experiment
    status: dict[str, int] = {}
    for i, model in enumerate(models, 1):
        out = out_dir_for(model, base)
        print(f"\n{'=' * 66}\n[{i}/{len(models)}] MODELO: {model}\n{'=' * 66}")
        argv = ["--models", model, "--out", str(out), "--n", str(n),
                "--parallel", str(parallel)]
        if cases:
            argv += ["--cases", cases]
        if fresh:
            argv += ["--fresh"]
        status[model] = experiment.main(argv)
        if status[model] == 2:  # erro de configuração (chave/API) — não adianta seguir
            print("Erro de configuração — interrompendo a matriz.")
            break
    return status


# ---------------------------------------------------------------------------
# Comparação (lê o que existe em disco; funciona mesmo com rodadas parciais)
# ---------------------------------------------------------------------------
def load_results(base: Path) -> dict[str, "object"]:
    """Descobre traces/exp04-*/ e reconstrói um RunResult por modelo."""
    from .experiment import _rebuild_from_disk
    results = {}
    for d in sorted(base.glob("exp04-*")):
        tp = d / "traces.jsonl"
        if not tp.exists():
            continue
        res = _rebuild_from_disk(tp)
        if not res.scores:
            continue
        # nome real do modelo: gravado em cada trace
        results[res.traces[0].model] = res
    return results


TOTAL_CASES = 17            # matriz completa do case
MIN_CASES_COMPARAVEL = 12   # abaixo disso, amostra pequena demais p/ o ranking
_PRECOS_PATH = Path(__file__).parent / "precos.yaml"


def load_precos() -> dict:
    """USD por 1M tokens por modelo (ver precos.yaml). Vazio se o arquivo faltar."""
    if not _PRECOS_PATH.exists():
        return {}
    import yaml
    return yaml.safe_load(_PRECOS_PATH.read_text()) or {}


def custo_usd(model: str, prompt_tokens: int, completion_tokens: int,
              precos: dict | None = None) -> float | None:
    p = (precos if precos is not None else load_precos()).get(model)
    if not p:
        return None
    return (prompt_tokens * float(p["prompt"]) + completion_tokens * float(p["completion"])) / 1e6


def pass_k_bootstrap_ci(res, k: int, n_boot: int = 1000, seed: int = 7) -> tuple[float, float]:
    """IC 95% do pass^k por bootstrap sobre CASOS (a unidade de amostragem)."""
    import random
    from math import comb
    rnd = random.Random(seed)
    per_case = []
    for _, (c, n) in res.successes_by_case().items():
        per_case.append(comb(c, k) / comb(n, k) if n >= k else 0.0)
    if not per_case:
        return (0.0, 0.0)
    vals = []
    for _ in range(n_boot):
        sample = [rnd.choice(per_case) for _ in per_case]
        vals.append(sum(sample) / len(sample))
    vals.sort()
    return (vals[int(0.025 * n_boot)], vals[int(0.975 * n_boot) - 1])


def _metrics_row(name, res):
    from .calibration import build_calibration
    cal = build_calibration(res.scores)
    ks = [n for _, n in res.successes_by_case().values()]
    k = min(ks) if ks else 1
    n_calls = [s.n_calls for s in res.scores]
    denials = sum(len(t.policy_denials) for t in res.traces)
    max_steps = sum(1 for t in res.traces if t.stop_reason == "max_steps")
    casos_cobertos = len({s.case_id for s in res.scores})
    from .policies import wilson_ci
    n_ep = len(res.scores)
    ok = sum(1 for s in res.scores if s.passed)
    p1_ci = wilson_ci(ok, n_ep) if n_ep else (0.0, 0.0)
    pk_ci = pass_k_bootstrap_ci(res, k) if k > 1 else None
    # telemetria (zero em traces anteriores à instrumentação)
    # médias SÓ sobre episódios com telemetria (rodadas antigas têm zero e diluiriam)
    tel = [t for t in res.traces if t.llm_calls and (t.prompt_tokens + t.completion_tokens) > 0]
    ptok = sum(t.prompt_tokens for t in tel)
    ctok = sum(t.completion_tokens for t in tel)
    lat = sum(t.latency_s for t in tel)
    com_telemetria = bool(tel)
    n_tel = len(tel) or 1
    custo_total = custo_usd(name, ptok, ctok) if com_telemetria else None
    return {
        "modelo": name, "episodios": n_ep, "k": k,
        "casos_cobertos": casos_cobertos,
        "comparavel": casos_cobertos >= MIN_CASES_COMPARAVEL,
        "pass@1": res.pass_at_1(), "pass@1_ci": p1_ci,
        "pass^k": res.pass_hat_k(k) if k > 1 else None, "pass^k_ci": pk_ci,
        "tokens_ep": (ptok + ctok) / n_tel if com_telemetria else None,
        "latencia_ep": lat / n_tel if com_telemetria else None,
        "custo_ep": (custo_total / n_tel) if custo_total is not None else None,
        "custo_total": custo_total, "n_telemetria": len(tel),
        "ECE": cal.ece, "Brier": cal.brier,
        "sub_esc": cal.matrix.missed_escalation, "sobre_esc": cal.matrix.over_escalation,
        "calls_medio": sum(n_calls) / max(len(n_calls), 1),
        "negacoes_gate": denials, "estouro_passos": max_steps,
        "falhas": res.failure_decomposition(),
    }


def _fig_comparativo(rows, results, fig_dir: Path) -> list[str]:
    """Figuras do comparativo (paleta validada do projeto)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    SURF, INK, BLUE, ORANGE = "#fcfcfb", "#0b0b0b", "#2a78d6", "#eb6834"
    MUTED = "#6b6b66"
    fig_dir.mkdir(parents=True, exist_ok=True)
    saved = []

    def _style(ax):
        ax.set_facecolor(SURF)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        for s in ("left", "bottom"):
            ax.spines[s].set_color(MUTED)
        ax.tick_params(colors=INK, labelsize=9)
        ax.yaxis.grid(True, color=MUTED, alpha=0.25, linewidth=0.6)
        ax.set_axisbelow(True)

    # figuras headline usam só modelos com cobertura suficiente; os parciais
    # entram no relatório em texto, não no gráfico (amostra pequena engana)
    rows = [r for r in rows if r["comparavel"]] or rows
    names = [f"{r['modelo'].split('/')[-1]}\n({r['casos_cobertos']}/{TOTAL_CASES} casos)"
             for r in rows]

    # ---- Fig 1: pass@1 vs pass^k por modelo (barras agrupadas) ----
    fig, ax = plt.subplots(figsize=(8.5, 4.2), facecolor=SURF)
    _style(ax)
    x = range(len(rows))
    w = 0.38
    p1 = [r["pass@1"] for r in rows]
    pk = [(r["pass^k"] or 0) for r in rows]
    p1_err = [[r["pass@1"] - r["pass@1_ci"][0] for r in rows],
              [r["pass@1_ci"][1] - r["pass@1"] for r in rows]]
    pk_err = [[(r["pass^k"] or 0) - (r["pass^k_ci"] or (0, 0))[0] for r in rows],
              [(r["pass^k_ci"] or (0, 0))[1] - (r["pass^k"] or 0) for r in rows]]
    ax.bar([i - w / 2 for i in x], p1, w, color=BLUE, label="pass@1", zorder=3,
           yerr=p1_err, error_kw={"ecolor": INK, "capsize": 3, "lw": 1})
    ax.bar([i + w / 2 for i in x], pk, w, color=ORANGE,
           label=f"pass^{rows[0]['k']}", zorder=3,
           yerr=pk_err, error_kw={"ecolor": INK, "capsize": 3, "lw": 1})
    for i, (a, b) in enumerate(zip(p1, pk)):
        top_a = rows[i]["pass@1_ci"][1]
        top_b = (rows[i]["pass^k_ci"] or (0, b))[1]
        ax.text(i - w / 2, top_a + 0.025, f"{a:.0%}", ha="center", fontsize=8.5, color=INK)
        ax.text(i + w / 2, top_b + 0.025, f"{b:.0%}", ha="center", fontsize=8.5, color=INK)
    ax.set_xticks(list(x), names, rotation=12)
    ax.set_ylim(0, 1.18)
    ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0], ["0%", "25%", "50%", "75%", "100%"])
    ax.legend(frameon=False, fontsize=9, loc="upper right")
    ax.set_title("Taxa de sucesso × estabilidade, por modelo (barras = IC 95%)",
                 color=INK, fontsize=11, loc="left")
    fig.tight_layout()
    p = fig_dir / "exp04-pass-por-modelo.png"
    fig.savefig(p, dpi=200, facecolor=SURF)
    plt.close(fig)
    saved.append(p.name)

    # ---- Fig 2: heatmap caso × modelo (taxa de sucesso, azul sequencial) ----
    from matplotlib.colors import LinearSegmentedColormap
    cases = sorted({s.case_id for res in results.values() for s in res.scores})
    grid = []
    for cid in cases:
        row = []
        for r in rows:  # já filtrado p/ comparáveis acima
            res = results[r["modelo"]]
            ss = [s for s in res.scores if s.case_id == cid]
            row.append(sum(s.passed for s in ss) / len(ss) if ss else float("nan"))
        grid.append(row)
    fig, ax = plt.subplots(figsize=(7.5, 0.42 * len(cases) + 1.6), facecolor=SURF)
    cmap = LinearSegmentedColormap.from_list("blues_seq", ["#e8f0fa", BLUE])
    im = ax.imshow(grid, cmap=cmap, vmin=0, vmax=1, aspect="auto")
    ax.set_xticks(range(len(names)), names, rotation=12, fontsize=8.5)
    ax.set_yticks(range(len(cases)), [c.replace("case_tkt_", "") for c in cases],
                  fontsize=8.5)
    ax.tick_params(colors=INK, length=0)
    for sp in ax.spines.values():
        sp.set_visible(False)
    for i in range(len(cases)):
        for j in range(len(names)):
            v = grid[i][j]
            if v == v:  # not NaN
                ax.text(j, i, f"{v:.0%}", ha="center", va="center", fontsize=7.5,
                        color=SURF if v > 0.55 else INK)
    ax.set_title("Taxa de sucesso por caso × modelo", color=INK, fontsize=11,
                 loc="left", pad=12)
    fig.colorbar(im, ax=ax, shrink=0.6).ax.tick_params(colors=INK, labelsize=8)
    fig.tight_layout()
    p = fig_dir / "exp04-heatmap-caso-modelo.png"
    fig.savefig(p, dpi=200, facecolor=SURF)
    plt.close(fig)
    saved.append(p.name)

    # ---- Fig 3: calibração (ECE) e sub-escalonamento ----
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.6), facecolor=SURF)
    for ax in axes:
        _style(ax)
    axes[0].bar(names, [r["ECE"] for r in rows], 0.55, color=BLUE, zorder=3)
    axes[0].set_title("ECE (menor = mais bem calibrado)", color=INK, fontsize=10,
                      loc="left")
    axes[1].bar(names, [r["sub_esc"] for r in rows], 0.55, color=ORANGE, zorder=3)
    axes[1].set_title("Sub-escalonamento (episódios)", color=INK, fontsize=10,
                      loc="left")
    for ax in axes:
        ax.set_xticks(range(len(names)), names, rotation=18, fontsize=8)
    fig.tight_layout()
    p = fig_dir / "exp04-calibracao-por-modelo.png"
    fig.savefig(p, dpi=200, facecolor=SURF)
    plt.close(fig)
    saved.append(p.name)

    # ---- Fig 4: fronteira custo × qualidade (só quando há telemetria) ----
    com_custo = [r for r in rows if r["custo_ep"] is not None]
    if len(com_custo) >= 2:
        fig, ax = plt.subplots(figsize=(7, 4.2), facecolor=SURF)
        _style(ax)
        for r in com_custo:
            ax.scatter(r["custo_ep"], r["pass@1"], s=70, color=BLUE, zorder=3,
                       edgecolor=SURF, linewidth=1.5)
            ax.annotate(r["modelo"].split("/")[-1], (r["custo_ep"], r["pass@1"]),
                        xytext=(6, 4), textcoords="offset points", fontsize=8.5, color=INK)
        ax.set_xscale("log")
        ax.set_xlabel("custo por episódio (US$, escala log)", color=INK, fontsize=9)
        ax.set_ylabel("pass@1", color=INK, fontsize=9)
        ax.set_ylim(0, 1.05)
        ax.set_title("Fronteira custo × qualidade (canto superior esquerdo = melhor)",
                     color=INK, fontsize=11, loc="left")
        fig.tight_layout()
        p = fig_dir / "exp04-custo-x-qualidade.png"
        fig.savefig(p, dpi=200, facecolor=SURF)
        plt.close(fig)
        saved.append(p.name)
    return saved


def compare(base: Path, report_path: Path) -> Path | None:
    from .report import build_report
    results = load_results(base)
    if not results:
        print(f"Nenhuma rodada exp04-* encontrada em {base}/.")
        return None
    rows = [_metrics_row(name, res) for name, res in results.items()]
    # comparáveis primeiro (cobertura suficiente), depois parciais; dentro de cada
    # grupo, por estabilidade. Ranking por pass^k só é justo entre completos.
    rows.sort(key=lambda r: (not r["comparavel"], -(r["pass^k"] or 0), -r["pass@1"]))

    figs = _fig_comparativo(rows, results, report_path.parent / "figuras")

    lines = ["# Experimento 04 — Comparativo de modelos", "",
             "Mesmo prompt (fingerprint por diretório), mesma bancada, mesmos seeds. "
             "A única variável é o modelo.", "",
             f"⚠️ Só modelos com ≥ {MIN_CASES_COMPARAVEL}/{TOTAL_CASES} casos cobertos "
             "entram no ranking e nas figuras. Os parciais (saldo OpenRouter esgotado "
             "antes de completar) aparecem no fim da tabela, marcados, e não são "
             "comparáveis por amostra pequena.", "",
             "| modelo | casos | epis. | pass@1 [IC95] | pass^k [IC95] | ECE | Brier "
             "| sub-esc | sobre-esc | calls/ep | negações | tokens/ep | s/ep | US$/ep |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        lo, hi = r["pass@1_ci"]
        p1 = f"{r['pass@1']:.0%} [{lo:.0%}–{hi:.0%}]"
        if r["pass^k"] is not None and r["pass^k_ci"]:
            klo, khi = r["pass^k_ci"]
            pk = f"{r['pass^k']:.0%} [{klo:.0%}–{khi:.0%}]"
        else:
            pk = "—"
        flag = "" if r["comparavel"] else " ⚠️parcial"
        tok = f"{r['tokens_ep']:,.0f}" if r["tokens_ep"] is not None else "—"
        lat = f"{r['latencia_ep']:.1f}" if r["latencia_ep"] is not None else "—"
        usd = f"{r['custo_ep']:.4f}" if r["custo_ep"] is not None else "—"
        lines.append(
            f"| `{r['modelo']}`{flag} | {r['casos_cobertos']}/{TOTAL_CASES} "
            f"| {r['episodios']} | {p1} | {pk} "
            f"| {r['ECE']} | {r['Brier']} | {r['sub_esc']} | {r['sobre_esc']} "
            f"| {r['calls_medio']:.1f} | {r['negacoes_gate']} | {tok} | {lat} | {usd} |")
    tel_note = [f"`{r['modelo'].split('/')[-1]}`: {r['n_telemetria']}/{r['episodios']} eps"
                for r in rows if r.get("n_telemetria")]
    if tel_note:
        lines += ["", "Telemetria (tokens/s/US$) é média sobre os episódios que a têm — "
                  + " · ".join(tel_note) + "."]
    if any(r["custo_ep"] is None for r in rows):
        lines += ["", "tokens/s/US$ = “—” quando a rodada é anterior à instrumentação de "
                  "telemetria (Exp04+) ou o modelo não está em `bancada/precos.yaml`. "
                  "Preços: listagem OpenRouter 05/09/2026 — conferir antes de citar."]
    lines += ["", "Decomposição de falhas por camada:", ""]
    for r in rows:
        falhas = " · ".join(f"{k}: {v}" for k, v in sorted(r["falhas"].items())) or "nenhuma"
        lines.append(f"- `{r['modelo']}`: {falhas}")
    lines += ["", "## Figuras", ""]
    for f in figs:
        lines.append(f"![{f}](figuras/{f})")
        lines.append("")
    lines += ["## Detalhe por modelo", "",
              build_report(results, title="").lstrip("# \n")]

    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("\n".join(lines))
    print(f"\nComparativo salvo em {report_path}")
    print(f"Figuras em {report_path.parent / 'figuras'}/: {', '.join(figs)}")
    return report_path


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--models", default=",".join(DEFAULT_MATRIX),
                    help="lista separada por vírgula (default: matriz padrão)")
    ap.add_argument("--n", type=int, default=5, help="execuções por caso (pass^k)")
    ap.add_argument("--cases", default="", help="subconjunto de casos (ids por vírgula)")
    ap.add_argument("--parallel", type=int, default=4)
    ap.add_argument("--base", default="traces", help="onde ficam os exp04-<modelo>/")
    ap.add_argument("--report", default="reports/experimento-04-modelos.md")
    ap.add_argument("--fresh", action="store_true")
    ap.add_argument("--compare-only", action="store_true",
                    help="não roda nada; só reagrega o que já está em disco")
    args = ap.parse_args(argv)

    base = Path(args.base)
    if not args.compare_only:
        models = [m.strip() for m in args.models.split(",") if m.strip()]
        status = run_all(models, args.n, args.parallel, base,
                         cases=args.cases, fresh=args.fresh)
        falhas = {m: s for m, s in status.items() if s != 0}
        if falhas:
            print(f"\nModelos com rodada incompleta: {list(falhas)} — "
                  "rode de novo para retomar; o comparativo abaixo usa o que há em disco.")
    compare(base, Path(args.report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
