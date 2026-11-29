"""End-to-end analysis of one subject: test pool, coverage, mutants, real faults."""
from __future__ import annotations

import importlib
import inspect
import pathlib
import random
import time
from dataclasses import dataclass, field

import numpy as np

from . import coverage as cov
from .executor import TestCase, load_code, run_one
from .generators import STRATEGIES, generate
from .mutation import (Mutant, bytecode_signature, compile_mutant, enumerate_sites)


@dataclass
class SubjectData:
    name: str
    source: str
    loc: int
    tests: list[TestCase]
    orig: list[tuple]
    stmt_lines: list[int]
    test_lines: np.ndarray         # T x L bool
    n_decisions: int
    test_branches: np.ndarray      # T x (2*D) bool
    mutants: list[Mutant]
    tce: list[str]                 # 'ok' | 'equivalent' | 'duplicate'
    kill: np.ndarray               # M x T bool
    executions: int
    mutant_time: float
    faults: list[tuple]
    fault_kill: np.ndarray         # F x T bool
    selection_check: dict = field(default_factory=dict)

    # convenience ------------------------------------------------------------
    @property
    def killable(self) -> np.ndarray:
        valid = np.array([t == "ok" for t in self.tce], dtype=bool)
        return valid & self.kill.any(axis=1)

    @property
    def valid_faults(self) -> np.ndarray:
        return self.fault_kill.any(axis=1)


def build_pool(name: str, specs: dict, per_strategy: int, seed: int) -> list[TestCase]:
    tests: list[TestCase] = []
    for fi, (func, domains) in enumerate(sorted(specs.items())):
        for si, strat in enumerate(STRATEGIES):
            rng = random.Random(seed * 1000 + fi * 10 + si)
            seen = set()
            for args in generate(domains, per_strategy, strat, rng):
                key = repr(args)
                if key in seen:
                    continue
                seen.add(key)
                tests.append(TestCase(len(tests), func, args, strat))
    return tests


def _coverage(source: str, filename: str, tests: list[TestCase]):
    inst = cov.instrument(source, filename)
    ns, rec = cov.load_instrumented(inst)
    lines = sorted(inst.stmt_lines)
    lidx = {ln: i for i, ln in enumerate(lines)}
    D = len(inst.decisions)
    TL = np.zeros((len(tests), len(lines)), dtype=bool)
    TB = np.zeros((len(tests), 2 * D), dtype=bool)
    for t in tests:
        rec.reset()
        rec.start()
        try:
            run_one(ns, t, timeout=1.0)
        finally:
            rec.stop()
        for ln in rec.lines:
            if ln in lidx:
                TL[t.tid, lidx[ln]] = True
        for did, val in rec.branches:
            TB[t.tid, 2 * did + (1 if val else 0)] = True
    return lines, TL, D, TB


def analyse(name: str, per_strategy: int = 50, seed: int = 7, selection_sample: int = 25,
            verbose: bool = True) -> SubjectData:
    specs_mod = importlib.import_module("subjects.specs")
    mod = importlib.import_module(f"subjects.{name}")
    path = pathlib.Path(inspect.getfile(mod))
    source = path.read_text()
    filename = f"<subject:{name}>"
    loc = sum(1 for ln in source.splitlines() if ln.strip() and not ln.strip().startswith("#"))

    tests = build_pool(name, specs_mod.SPECS[name], per_strategy, seed)
    orig_ns = load_code(compile(source, filename, "exec"))
    orig = [run_one(orig_ns, t) for t in tests]
    lines, TL, D, TB = _coverage(source, filename, tests)
    lidx = {ln: i for i, ln in enumerate(lines)}

    # ---------------------------------------------------------------- mutants
    orig_sig = bytecode_signature(compile(source, filename, "exec"))
    mutants = enumerate_sites(source)
    tce, sigs = [], {}
    K = np.zeros((len(mutants), len(tests)), dtype=bool)
    executions = 0
    t0 = time.perf_counter()
    for m in mutants:
        code = compile_mutant(source, m, filename)
        sig = bytecode_signature(code)
        if sig == orig_sig:
            tce.append("equivalent")
            continue
        if sig in sigs:
            tce.append("duplicate")
            K[m.mid] = K[sigs[sig]]
            continue
        sigs[sig] = m.mid
        tce.append("ok")
        try:
            ns = load_code(code)
        except BaseException:  # mutant fails at import: killed by every test
            K[m.mid] = True
            continue
        col = lidx.get(m.lineno)
        cand = np.nonzero(TL[:, col])[0] if col is not None else np.arange(len(tests))
        for ti in cand:
            executions += 1
            if run_one(ns, tests[ti]) != orig[ti]:
                K[m.mid, ti] = True
    mutant_time = time.perf_counter() - t0

    # sanity check of coverage-based test selection on a random sample
    rng = random.Random(seed)
    ok_ids = [m.mid for m in mutants if tce[m.mid] == "ok"]
    sample = rng.sample(ok_ids, min(selection_sample, len(ok_ids)))
    t1 = time.perf_counter()
    agree = 0
    for mid in sample:
        ns = load_code(compile_mutant(source, mutants[mid], filename))
        full = np.array([run_one(ns, t) != o for t, o in zip(tests, orig)])
        agree += int(np.array_equal(full, K[mid]))
    full_time = time.perf_counter() - t1
    sel_check = {"sampled": len(sample), "identical": agree, "full_time_sample": full_time,
                 "full_executions_sample": len(sample) * len(tests)}

    # ----------------------------------------------------------------- faults
    faults = specs_mod.FAULTS[name]
    FK = np.zeros((len(faults), len(tests)), dtype=bool)
    for i, (fid, cls, desc, old, new) in enumerate(faults):
        assert source.count(old) == 1, f"{fid}: pattern occurs {source.count(old)} times"
        fsrc = source.replace(old, new)
        ns = load_code(compile(fsrc, filename, "exec"))
        for t, o in zip(tests, orig):
            if run_one(ns, t) != o:
                FK[i, t.tid] = True

    data = SubjectData(name, source, loc, tests, orig, lines, TL, D, TB, mutants, tce, K,
                       executions, mutant_time, faults, FK, sel_check)
    if verbose:
        print(f"[{name}] LOC={loc} tests={len(tests)} stmts={len(lines)} decisions={D} "
              f"mutants={len(mutants)} (equiv={tce.count('equivalent')}, dup={tce.count('duplicate')}) "
              f"killable={int(data.killable.sum())} faults_detectable={int(data.valid_faults.sum())}/{len(faults)} "
              f"time={mutant_time:.1f}s execs={executions} sel_ok={agree}/{len(sample)}", flush=True)
    return data
