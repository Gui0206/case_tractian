"""Runner da Bancada: matriz casos × execuções, pass^k e decomposição de falhas.

pass^k (τ-bench): com c sucessos em n tentativas i.i.d. do mesmo caso,
pass^k = C(c, k) / C(n, k) — probabilidade de acertar k vezes SEGUIDAS.
Mede confiabilidade, que o pass@1 médio esconde.
"""
from __future__ import annotations

import json
from collections import Counter
from dataclasses import dataclass, field
from math import comb
from pathlib import Path
from typing import Any, Callable

from plantonista.agent import run_episode
from plantonista.llm import LLMBackend
from plantonista.schemas import EpisodeTrace

from .labels import LABELS
from .layers import LayerScores, score_episode

BackendFactory = Callable[[dict[str, Any], int], LLMBackend]
# factory(case, run_index) -> backend  (permite roteiros que variam por execução)


@dataclass
class RunResult:
    traces: list[EpisodeTrace] = field(default_factory=list)
    scores: list[LayerScores] = field(default_factory=list)

    # ---- métricas ----
    def successes_by_case(self) -> dict[str, tuple[int, int]]:
        by: dict[str, list[bool]] = {}
        for s in self.scores:
            by.setdefault(s.case_id, []).append(s.passed)
        return {cid: (sum(v), len(v)) for cid, v in by.items()}

    def pass_hat_k(self, k: int) -> float:
        """Média entre casos de C(c,k)/C(n,k)."""
        vals = []
        for c, n in self.successes_by_case().values():
            if n < k:
                continue
            vals.append(comb(c, k) / comb(n, k) if c >= k else 0.0)
        return sum(vals) / len(vals) if vals else 0.0

    def pass_at_1(self) -> float:
        total = len(self.scores)
        return sum(s.passed for s in self.scores) / total if total else 0.0

    def failure_decomposition(self) -> dict[str, int]:
        counter: Counter[str] = Counter()
        for s in self.scores:
            for layer in s.failed_layers:
                counter[layer] += 1
        return dict(counter)

    def flaky_cases(self) -> list[str]:
        return [cid for cid, (c, n) in self.successes_by_case().items() if 0 < c < n]

    # ---- persistência ----
    def save(self, out_dir: Path) -> None:
        out_dir.mkdir(parents=True, exist_ok=True)
        with (out_dir / "traces.jsonl").open("w") as f:
            for t in self.traces:
                f.write(t.model_dump_json() + "\n")
        with (out_dir / "scores.jsonl").open("w") as f:
            for s in self.scores:
                f.write(json.dumps(s.__dict__, ensure_ascii=False, default=str) + "\n")


class RateLimiter:
    """Token bucket thread-safe: garante no máximo `rate_per_min` inícios por minuto.
    Compartilhado entre workers — o paralelismo respeita o rate limit do provedor."""

    def __init__(self, rate_per_min: float):
        import threading
        import time
        self._interval = 60.0 / rate_per_min if rate_per_min > 0 else 0.0
        self._lock = threading.Lock()
        self._next_at = time.monotonic()

    def acquire(self) -> None:
        import time
        if self._interval <= 0:
            return
        with self._lock:
            now = time.monotonic()
            wait = self._next_at - now
            self._next_at = max(now, self._next_at) + self._interval
        if wait > 0:
            time.sleep(wait)


def run_matrix(factory: BackendFactory, cases: list[dict[str, Any]], base_url: str,
               *, n_runs: int = 1, seed: str | None = None,
               progress: Callable[[str], None] | None = None,
               parallel: int = 1, rate_per_min: float = 0.0,
               seed_fn: Callable[[dict[str, Any]], str | None] | None = None) -> RunResult:
    """Executa a matriz casos × runs.

    parallel=1 → sequencial (comportamento original). parallel=N → N workers em
    threads; um RateLimiter compartilhado limita inícios de episódio por minuto
    (rate limit é do provedor de LLM, não por worker). Episódios são independentes
    por construção (backend próprio, cliente HTTP próprio), então paralelizar não
    muda resultado — só wall-clock. Resultados voltam ordenados por (caso, run).
    """
    jobs = []
    for case in cases:
        if LABELS.get(case["id"]) is None:
            continue
        case_seed = seed if seed is not None else (seed_fn(case) if seed_fn else None)
        for run_idx in range(n_runs):
            jobs.append((case, run_idx, case_seed))

    limiter = RateLimiter(rate_per_min)

    def _one(job):
        case, run_idx, case_seed = job
        limiter.acquire()
        backend = factory(case, run_idx)
        trace = run_episode(case, backend, base_url, seed=case_seed, run_index=run_idx)
        score = score_episode(trace, LABELS[case["id"]])
        if progress:
            status = "PASS" if score.passed else f"FAIL[{','.join(score.failed_layers)}]"
            progress(f"{case['id']} run{run_idx}: {status}")
        return trace, score

    result = RunResult()
    if parallel <= 1:
        outs = [_one(j) for j in jobs]
    else:
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=parallel) as pool:
            outs = list(pool.map(_one, jobs))
    order = {(c["id"], r): i for i, (c, r, _) in enumerate(jobs)}
    outs.sort(key=lambda ts: order[(ts[0].case_id, ts[0].run_index)])
    for trace, score in outs:
        result.traces.append(trace)
        result.scores.append(score)
    return result


def load_cases(path: Path) -> list[dict[str, Any]]:
    return json.loads(path.read_text())
