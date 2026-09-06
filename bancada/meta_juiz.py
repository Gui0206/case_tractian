"""Meta-avaliação do juiz L5 (H6): concordância do juiz barato com o gabarito de referência.

Referência: `bancada/rotulos_referencia.jsonl` — 50 episódios reais do Exp04, rotulados
item a item na rubrica DEFAULT_RUBRIC por um juiz de referência forte (LLM, ver
reports/rotulacao-referencia.md para método e ressalvas). O juiz barato (o que roda na
bancada em escala) avalia os mesmos 50 e este módulo calcula, por item e no total:
acurácia e kappa de Cohen.

Critério pré-registrado (PROTOCOLO-EXPERIMENTAL.md, H6): kappa >= 0,6 para o L5 poder
entrar no `passed`. Abaixo disso, continua fora — e o número é reportado do mesmo jeito.

Uso:
    python -m bancada.meta_juiz --models "google/gemini-3.8-flash-20260902"
    python -m bancada.meta_juiz --models "a,b,c"      # júri (voto majoritário)
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from plantonista.schemas import EpisodeTrace

from .judge import DEFAULT_RUBRIC, judge_agreement, judge_episode, jury_episode

ROOT = Path(__file__).parent.parent
REF_PATH = Path(__file__).parent / "rotulos_referencia.jsonl"


def load_reference(path: Path = REF_PATH) -> list[dict]:
    return [json.loads(l) for l in path.read_text().splitlines() if l.strip()]


def find_trace(case_id: str, run_index: int, model: str, base: Path) -> EpisodeTrace | None:
    """Localiza o episódio rotulado nos traces/exp04-*/ (pelo trio caso/run/modelo)."""
    for d in base.glob("exp04-*"):
        tp = d / "traces.jsonl"
        if not tp.exists():
            continue
        for line in tp.read_text().splitlines():
            if not line.strip():
                continue
            if f'"{case_id}"' not in line:
                continue
            t = EpisodeTrace.model_validate_json(line)
            if t.case_id == case_id and t.run_index == run_index and t.model == model:
                return t
    return None


def run_meta(judges, refs: list[dict], tickets: dict[str, str], base: Path,
             progress=None) -> dict:
    """Julga cada episódio de referência e devolve concordância por item e total."""
    per_item: dict[str, tuple[list[bool], list[bool]]] = {i: ([], []) for i, _ in DEFAULT_RUBRIC}
    rows = []
    for k, ref in enumerate(refs):
        trace = find_trace(ref["case_id"], ref["run_index"], ref["model"], base)
        if trace is None:
            continue
        ticket = tickets.get(ref["case_id"], "")
        res = (judge_episode(trace, ticket, judges[0]) if len(judges) == 1
               else jury_episode(trace, ticket, judges))
        row = {"case_id": ref["case_id"], "run_index": ref["run_index"], "model": ref["model"],
               "parsed": res.parsed}
        for item, _ in DEFAULT_RUBRIC:
            j, h = res.item(item), bool(ref["labels"][item])
            per_item[item][0].append(j)
            per_item[item][1].append(h)
            row[item] = {"juiz": j, "ref": h}
        rows.append(row)
        if progress:
            progress(k + 1, len(refs), row)
    n_parsed = sum(1 for r in rows if r["parsed"])
    out = {"n": len(rows), "n_parsed": n_parsed, "por_item": {}, "rows": rows,
           "valido": bool(rows) and n_parsed / len(rows) >= 0.9}
    all_j: list[bool] = []
    all_h: list[bool] = []
    for item, (j, h) in per_item.items():
        if j:
            out["por_item"][item] = judge_agreement(j, h)
            all_j += j
            all_h += h
    out["total"] = judge_agreement(all_j, all_h) if all_j else {}
    return out


def write_report(meta: dict, judge_label: str, path: Path) -> Path:
    total = meta.get("total", {})
    ok = total.get("kappa", 0) >= 0.6
    parse_line = (f"**Respostas do juiz legíveis (JSON completo):** {meta['n_parsed']}/{meta['n']}"
                  + ("" if meta["valido"] else
                     " — ⚠️ **MEDIÇÃO INVÁLIDA**: menos de 90% legíveis (resposta truncada/ilegível "
                     "conta como reprovação e derruba o kappa artificialmente). Corrija o teto de "
                     "tokens/formatação do juiz e rode de novo antes de interpretar qualquer número."))
    veredito = ("(sem veredito — medição inválida)" if not meta["valido"] else
                "✅ atinge o critério pré-registrado (≥ 0,60): L5 pode entrar no `passed`." if ok else
                "❌ abaixo do critério pré-registrado (≥ 0,60): L5 segue fora do `passed`.")
    lines = ["# Meta-avaliação do juiz L5 (H6)", "",
             f"**Juiz avaliado:** `{judge_label}` · **Episódios:** {meta['n']} "
             f"(referência: `bancada/rotulos_referencia.jsonl`)", "", parse_line, "",
             f"**Total** — acurácia {total.get('accuracy', 0):.0%} · "
             f"**kappa {total.get('kappa', 0):.2f}** → " + veredito,
             "", "| item | acurácia | kappa | n |", "|---|---|---|---|"]
    for item, m in meta["por_item"].items():
        lines.append(f"| {item} | {m['accuracy']:.0%} | {m['kappa']:.2f} | {m['n']} |")
    lines += ["", "Kappa por item pode ficar instável quando um dos lados quase não tem "
              "reprovações (prevalência baixa) — leia junto com a acurácia e a nota de "
              "prevalência em reports/rotulacao-referencia.md.", "",
              "## Discordâncias", "", "| caso | run | modelo | item | juiz | referência |",
              "|---|---|---|---|---|---|"]
    for r in meta["rows"]:
        for item, _ in DEFAULT_RUBRIC:
            v = r[item]
            if v["juiz"] != v["ref"]:
                lines.append(f"| {r['case_id']} | {r['run_index']} | {r['model'].split('/')[-1]} "
                             f"| {item} | {'✓' if v['juiz'] else '✗'} | {'✓' if v['ref'] else '✗'} |")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n")
    return path


def main(argv: list[str] | None = None) -> int:
    from plantonista import config
    from plantonista.llm import LLMBackendError, openrouter_chain

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--models", required=True, help="1 juiz, ou vários (júri) por vírgula")
    ap.add_argument("--base", default="traces")
    ap.add_argument("--report", default="reports/meta-avaliacao-juiz.md")
    args = ap.parse_args(argv)
    config.load_env()

    models = [m.strip() for m in args.models.split(",") if m.strip()]
    cache = Path(args.base) / "meta-juiz-cache"
    try:
        # teto alto p/ o juiz: modelos com raciocínio oculto gastam o teto pensando
        judges = [openrouter_chain(cache_dir=cache, models=[m], salt=f"juiz:{m}",
                                   max_tokens=8192)
                  for m in models]
    except LLMBackendError as exc:
        print(f"ERRO: {exc}")
        return 2
    cases_path = config.material_dir() / "agent-input" / "cases.json"
    tickets = {c["id"]: c["message"] for c in json.loads(cases_path.read_text())}
    refs = load_reference()
    print(f"Meta-avaliação: {len(refs)} episódios de referência · juiz={models}")

    def _p(i, n, row):
        print(f"  [{i}/{n}] {row['case_id']} r{row['run_index']} ({row['model'].split('/')[-1]})")

    try:
        meta = run_meta(judges, refs, tickets, Path(args.base), progress=_p)
    except LLMBackendError as exc:
        print(f"ABORTADO: {exc} — rode de novo (cache preserva o progresso).")
        return 1
    path = write_report(meta, "+".join(models), Path(args.report))
    t = meta.get("total", {})
    print(f"\nlegíveis {meta['n_parsed']}/{meta['n']} · kappa total = {t.get('kappa')} · "
          f"acurácia = {t.get('accuracy')} → {path}")
    if not meta["valido"]:
        print("⚠️  MEDIÇÃO INVÁLIDA (respostas truncadas/ilegíveis). Veja o relatório.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
