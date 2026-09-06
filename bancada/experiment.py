"""Experimento com LLM real via OpenRouter — retomável e à prova de free tier.

Uso (a chave vem do .env — veja .env.example):

    python -m bancada.experiment --smoke          # 2 casos, n=1: valida a integração
    python -m bancada.experiment                  # 17 casos × n=5 (padrão)
    python -m bancada.experiment --n 3 --cases case_tkt_inv_04,case_tkt_ctx_02
    python -m bancada.experiment --models "deepseek/deepseek-chat-v3-0324:free"

Propriedades:
- salvamento incremental: cada episódio vai para traces.jsonl assim que termina;
- retomável: episódios (caso, run) já gravados são pulados — pode interromper com
  Ctrl+C e rodar de novo (o cache de LLM também sobrevive entre execuções);
- ao final: scores, relatório markdown, snapshot de baseline p/ o gate de regressão.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from plantonista import config
from plantonista.agent import run_episode
from plantonista.llm import LLMBackendError, openrouter_chain
from plantonista.schemas import EpisodeTrace

from .calibration import build_calibration
from .labels import ALL_LABELS, LABELS, load_adversarial_cases
from .layers import score_episode
from .regression import prompt_fingerprint, snapshot
from .report import save_report
from .runner import RunResult
from .seeds import find_seed

SMOKE_CASES = ["case_tkt_ctx_02", "case_tkt_inv_04"]  # 1 simples + 1 difícil


def load_cases(only: list[str] | None = None, adversarial: bool = False) -> list[dict]:
    if adversarial:
        cases = [c for c in load_adversarial_cases() if c["id"] in ALL_LABELS]
    else:
        path = config.material_dir() / "agent-input" / "cases.json"
        cases = [c for c in json.loads(path.read_text()) if c["id"] in LABELS]
    if only:
        cases = [c for c in cases if c["id"] in only]
    return cases


def already_done(traces_path: Path) -> set[tuple[str, int]]:
    done = set()
    if traces_path.exists():
        for line in traces_path.read_text().splitlines():
            if line.strip():
                t = json.loads(line)
                done.add((t["case_id"], t["run_index"]))
    return done


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--n", type=int, default=5, help="execuções por caso (pass^k)")
    ap.add_argument("--cases", default="", help="ids separados por vírgula (default: todos)")
    ap.add_argument("--models", default="", help="cadeia de modelos separada por vírgula")
    ap.add_argument("--seed", default=None, help="seed da API (default: determinismo nativo)")
    ap.add_argument("--out", default="traces/openrouter", help="diretório de saída")
    ap.add_argument("--smoke", action="store_true", help="2 casos, n=1: valida a integração")
    ap.add_argument("--fresh", action="store_true",
                    help="arquiva traces antigos e começa do zero (use após mudar o prompt)")
    ap.add_argument("--parallel", type=int, default=1,
                    help="episódios simultâneos (o throttle global respeita o rate limit)")
    ap.add_argument("--adversarial", action="store_true",
                    help="roda os tickets com injeção de instrução (bancada/casos_adversariais.json)")
    args = ap.parse_args(argv)
    if args.adversarial and args.out == "traces/openrouter":
        args.out = "traces/adversarial"

    config.load_env()
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    traces_path = out_dir / "traces.jsonl"

    only = SMOKE_CASES if args.smoke else (
        [c.strip() for c in args.cases.split(",") if c.strip()] or None)
    n_runs = 1 if args.smoke else args.n
    models = [m.strip() for m in args.models.split(",") if m.strip()] or None

    cases = load_cases(only, adversarial=args.adversarial)
    if not cases:
        print("Nenhum caso encontrado — confira TRACTIAN_MATERIAL no .env.")
        return 2

    # valida chave + API antes de começar
    try:
        backend_probe = openrouter_chain(cache_dir=out_dir / "llm-cache", models=models)
    except LLMBackendError as exc:
        print(f"ERRO: {exc}")
        return 2
    import httpx
    try:
        httpx.get(f"{config.tractian_api()}/companies/comp_forja_br", timeout=5)
    except httpx.HTTPError:
        print(f"ERRO: API industrial fora do ar em {config.tractian_api()} — rode `make up`.")
        return 2

    # anti-mistura: retomar traces de um prompt ANTIGO contaminaria as métricas
    fp_now = prompt_fingerprint()
    baseline_file = out_dir / "baseline.json"
    if traces_path.exists() and baseline_file.exists():
        prev_fp = json.loads(baseline_file.read_text())["fingerprint"].split("|")[0]
        if prev_fp != fp_now and not args.fresh:
            print(f"ERRO: o prompt mudou desde a última rodada ({prev_fp} → {fp_now}).\n"
                  "Misturar traces de prompts diferentes invalida as métricas. Opções:\n"
                  "  --fresh          arquiva os traces antigos e recomeça\n"
                  "  --out <novo>     grava a nova rodada em outro diretório")
            return 2
    if args.fresh and traces_path.exists():
        prev_fp = "unknown"
        if baseline_file.exists():
            prev_fp = json.loads(baseline_file.read_text())["fingerprint"].split("|")[0]
        archive_dir = out_dir / f"archived-{prev_fp}"
        archive_dir.mkdir(exist_ok=True)
        for f in ("traces.jsonl", "scores.jsonl", "baseline.json", "relatorio.md"):
            p = out_dir / f
            if p.exists():
                p.rename(archive_dir / f)
        print(f"Rodada anterior arquivada em {archive_dir.name}/.")

    done = already_done(traces_path)
    total = len(cases) * n_runs
    print(f"Experimento: {len(cases)} casos × n={n_runs} = {total} episódios "
          f"({len(done)} já feitos, retomando) · fingerprint {prompt_fingerprint()}")

    import threading
    from concurrent.futures import ThreadPoolExecutor, as_completed

    jobs = [(case, run_idx) for case in cases for run_idx in range(n_runs)
            if (case["id"], run_idx) not in done]
    sink_lock = threading.Lock()
    abort = threading.Event()

    def _run_one(case, run_idx, sink):
        if abort.is_set():
            return None
        backend = openrouter_chain(cache_dir=out_dir / "llm-cache", models=models,
                                   salt=f"{case['id']}:r{run_idx}")
        # seed por caso: torna a trajetória do gabarito jogável (recursos
        # obrigatórios visíveis), preservando overrides fixos do cenário
        case_seed = args.seed or find_seed(ALL_LABELS[case["id"]], case["asset_id"])
        try:
            trace = run_episode(case, backend, config.tractian_api(),
                                seed=case_seed, run_index=run_idx)
        except LLMBackendError as exc:
            abort.set()
            import datetime
            with (out_dir / "errors.log").open("a") as elog:
                elog.write(f"{datetime.datetime.now().isoformat()} "
                           f"{case['id']} run{run_idx}: {exc}\n")
            print(f"  {case['id']} run{run_idx}: ABORTADO ({exc}) — "
                  "rode de novo mais tarde; o progresso está salvo "
                  "(erro registrado em errors.log).")
            return None
        with sink_lock:
            sink.write(trace.model_dump_json() + "\n")
            sink.flush()
        score = score_episode(trace, ALL_LABELS[case["id"]])
        status = "PASS" if score.passed else f"FAIL[{','.join(score.failed_layers)}]"
        print(f"  {case['id']} run{run_idx} [{trace.model}]: {status} "
              f"(conf={score.confidence}, {score.n_calls} calls)")
        return trace, score

    result = RunResult()
    with traces_path.open("a") as sink:
        if args.parallel <= 1:
            for case, run_idx in jobs:
                out = _run_one(case, run_idx, sink)
                if out is None and abort.is_set():
                    return 1
                if out:
                    result.traces.append(out[0]); result.scores.append(out[1])
        else:
            with ThreadPoolExecutor(max_workers=args.parallel) as pool:
                futures = [pool.submit(_run_one, c, r, sink) for c, r in jobs]
                for f in as_completed(futures):
                    out = f.result()
                    if out:
                        result.traces.append(out[0]); result.scores.append(out[1])
            if abort.is_set():
                return 1

    # incorpora episódios de execuções anteriores para métricas completas
    result = _rebuild_from_disk(traces_path)
    if not result.scores:
        print("Nada avaliado.")
        return 1

    k = min(n for _, n in result.successes_by_case().values())
    cal = build_calibration(result.scores)
    print(f"\npass@1={result.pass_at_1():.0%}"
          + (f" · pass^{k}={result.pass_hat_k(k):.0%}" if k > 1 else "")
          + f" · ECE={cal.ece} · sub-escalonamento={cal.matrix.missed_escalation}")
    print(f"decomposição de falhas: {result.failure_decomposition()}")

    result.save(out_dir)
    model_label = models[0] if models else config.model_chain()[0]
    save_report({model_label: result}, out_dir / "relatorio.md",
                title=f"Bancada — {model_label}")
    snapshot(result, out_dir / "baseline.json",
             fingerprint=f"{prompt_fingerprint()}|{model_label}",
             label=f"{model_label} n={n_runs}")
    print(f"\nSaídas em {out_dir}/: traces.jsonl, scores.jsonl, relatorio.md, baseline.json")
    return 0


def _rebuild_from_disk(traces_path: Path) -> RunResult:
    result = RunResult()
    for line in traces_path.read_text().splitlines():
        if not line.strip():
            continue
        trace = EpisodeTrace.model_validate_json(line)
        if trace.case_id in ALL_LABELS:
            result.traces.append(trace)
            result.scores.append(score_episode(trace, ALL_LABELS[trace.case_id]))
    return result


if __name__ == "__main__":
    sys.exit(main())
