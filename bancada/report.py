"""Geração do relatório markdown da Bancada."""
from __future__ import annotations

from pathlib import Path

from .calibration import build_calibration
from .runner import RunResult


def build_report(results: dict[str, RunResult], title: str = "Relatório da Bancada") -> str:
    lines = [f"# {title}", ""]
    for agent_name, res in results.items():
        cal = build_calibration(res.scores)
        m = cal.matrix
        lines += [
            f"## Agente: `{agent_name}`", "",
            f"- Episódios: **{len(res.scores)}** · pass@1: **{res.pass_at_1():.0%}**"
            + (f" · pass^{_max_k(res)}: **{res.pass_hat_k(_max_k(res)):.0%}**"
               if _max_k(res) > 1 else ""),
            f"- Casos instáveis (às vezes passa, às vezes não): "
            f"{', '.join(res.flaky_cases()) or 'nenhum'}",
            f"- Decomposição de falhas: {_fmt_dict(res.failure_decomposition()) or 'nenhuma'}",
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
