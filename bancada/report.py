"""Geração do relatório markdown da Bancada."""
from __future__ import annotations

from pathlib import Path

from .calibration import build_calibration
from .runner import RunResult


def build_report(results: dict[str, RunResult], title: str = "Relatório da Bancada") -> str:
    lines = [f"# {title}", ""]
    from .policies import wilson_ci
    for agent_name, res in results.items():
        cal = build_calibration(res.scores)
        m = cal.matrix
        n_ep = len(res.scores)
        lo, hi = wilson_ci(sum(1 for s in res.scores if s.passed), n_ep) if n_ep else (0, 0)
        tel = [t for t in res.traces if t.llm_calls and (t.prompt_tokens + t.completion_tokens)]
        tel_line = ""
        if tel:
            tok = sum(t.prompt_tokens + t.completion_tokens for t in tel) / len(tel)
            lat = sum(t.latency_s for t in tel) / len(tel)
            tel_line = (f"- Telemetria ({len(tel)} eps): **{tok:,.0f} tokens/ep** · "
                        f"**{lat:.1f} s/ep** · cache hits: {sum(t.cache_hits for t in tel)}")
        lines += [
            f"## Agente: `{agent_name}`", "",
            f"- Episódios: **{n_ep}** · pass@1: **{res.pass_at_1():.0%}** "
            f"[IC95 {lo:.0%}–{hi:.0%}]"
            + (f" · pass^{_max_k(res)}: **{res.pass_hat_k(_max_k(res)):.0%}**"
               if _max_k(res) > 1 else ""),
            f"- Casos instáveis (às vezes passa, às vezes não): "
            f"{', '.join(res.flaky_cases()) or 'nenhum'}",
            f"- Decomposição de falhas: {_fmt_dict(res.failure_decomposition()) or 'nenhuma'}",
            *([tel_line] if tel_line else []),
            "",
            "### Escalonamento (matriz 2×2)",
            "",
            "| | previsto: resolve | previsto: escala |",
            "|---|---|---|",
            f"| **rótulo: resolve** | ✅ {m.correct_handle} | 🟡 sobre-escalonamento: "
            f"{m.over_escalation} |",
            f"| **rótulo: escala** | 🔴 sub-escalonamento: {m.missed_escalation} | ✅ "
            f"{m.correct_escalate} |",
            "",
            f"### Calibração — ECE: **{cal.ece}** · Brier: **{cal.brier}**", "",
            "| threshold | cobertura | risco | n |",
            "|---|---|---|---|",
        ]
        for p in cal.curve:
            lines.append(f"| ≥{p.threshold} | {p.coverage:.0%} | {p.risk:.0%} | {p.n_covered} |")
        lines += ["", "### Por caso", "",
                  "| caso | runs | sucessos | camadas que falharam |", "|---|---|---|---|"]
        by_case: dict[str, list] = {}
        for s in res.scores:
            by_case.setdefault(s.case_id, []).append(s)
        for cid, ss in sorted(by_case.items()):
            failed = sorted({layer for s in ss for layer in s.failed_layers})
            lines.append(f"| {cid} | {len(ss)} | {sum(s.passed for s in ss)} | "
                         f"{', '.join(failed) or '-'} |")
        lines.append("")
    return "\n".join(lines)


def _max_k(res: RunResult) -> int:
    ns = [n for _, n in res.successes_by_case().values()]
    return min(ns) if ns else 1


def _fmt_dict(d: dict) -> str:
    return " · ".join(f"{k}: {v}" for k, v in sorted(d.items()))


def save_report(results: dict[str, RunResult], path: Path,
                title: str = "Relatório da Bancada") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(build_report(results, title))
    return path
