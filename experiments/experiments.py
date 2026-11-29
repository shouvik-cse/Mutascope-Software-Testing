"""Stage 2: research-question experiments on the kill/coverage matrices.

RQ1  size, coverage and mutation score (with and without controlling size)
RQ2  mutation score vs. real-fault detection
RQ3  adequacy criteria (statement / branch / mutation / selective) vs. fault detection
RQ4  black-box generation strategies (RAND / BVA / ART)
RQ5  mutation operators: cost, redundancy, coupling to real faults; execution cost
"""
from __future__ import annotations

import json
import pathlib
import pickle
import sys
from collections import defaultdict

import numpy as np
from scipy import stats

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
RAW = ROOT / "results" / "raw"
OUT = ROOT / "results"
RNG = np.random.default_rng(2026)
SELECTIVE = {"AOR", "ROR", "COR", "AUG"}   # analogue of Offutt's E-selective set


def load():
    data = {}
    for p in sorted(RAW.glob("*.pkl")):
        with open(p, "rb") as f:
            data[p.stem] = pickle.load(f)
    return data


class Ctx:
    """Pre-sliced matrices of one subject."""

    def __init__(self, d):
        self.d = d
        self.T = len(d.tests)
        self.TL = d.test_lines
        self.TB = d.test_branches
        kill_ok = d.killable
        self.K = d.kill[kill_ok].T.copy()                     # T x M'
        self.ops = np.array([d.mutants[i].operator for i in np.nonzero(kill_ok)[0]])
        self.F = d.fault_kill[d.valid_faults].T.copy()       # T x F'
        self.fault_ids = [f[0] for f, v in zip(d.faults, d.valid_faults) if v]
        self.origin = np.array([t.origin for t in d.tests])
        self.func = np.array([t.func for t in d.tests])

    def metrics(self, S):
        return (self.TL[S].any(0).mean(), self.TB[S].any(0).mean(),
                self.K[S].any(0).mean(), self.F[S].any(0).mean())


def tau(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    if np.ptp(x) == 0 or np.ptp(y) == 0:
        return float("nan"), float("nan")
    r = stats.kendalltau(x, y)
    return float(r.statistic), float(r.pvalue)


# ------------------------------------------------------------------- RQ1/RQ2
def rq1_rq2(ctxs, n_suites=1000, fixed_sizes=(5, 10, 20, 40), n_fixed=500):
    out = {"uncontrolled": {}, "controlled": {}}
    scatter = {}
    for name, c in ctxs.items():
        rows = []
        for _ in range(n_suites):
            s = int(RNG.integers(1, 101))
            S = RNG.choice(c.T, size=s, replace=False)
            rows.append((s, *c.metrics(S)))
        a = np.array(rows)
        out["uncontrolled"][name] = {
            "size_MS": tau(a[:, 0], a[:, 3]), "stmt_MS": tau(a[:, 1], a[:, 3]),
            "branch_MS": tau(a[:, 2], a[:, 3]), "MS_FD": tau(a[:, 3], a[:, 4]),
            "branch_FD": tau(a[:, 2], a[:, 4]), "size_FD": tau(a[:, 0], a[:, 4])}
        out["controlled"][name] = {}
        for s in fixed_sizes:
            b = np.array([c.metrics(RNG.choice(c.T, size=s, replace=False)) for _ in range(n_fixed)])
            out["controlled"][name][s] = {
                "stmt_MS": tau(b[:, 0], b[:, 2]), "branch_MS": tau(b[:, 1], b[:, 2]),
                "MS_FD": tau(b[:, 2], b[:, 3]), "branch_FD": tau(b[:, 1], b[:, 3]),
                "mean": b.mean(0).tolist()}
            if s == 10:
                scatter[name] = b.tolist()
    return out, scatter


# ----------------------------------------------------------------------- RQ3
def greedy_adequate(cover, rng):
    """Random-order greedy: add a test iff it covers something new; stop at the
    pool's maximum attainable coverage.  Returns indices."""
    target = cover.any(0)
    need = target.sum()
    got = np.zeros(cover.shape[1], dtype=bool)
    chosen = []
    for t in rng.permutation(cover.shape[0]):
        new = cover[t] & ~got
        if new.any():
            got |= new
            chosen.append(t)
            if got.sum() == need:
                break
    return np.array(chosen)


def rq3(ctxs, reps=200):
    res = {}
    perfault = defaultdict(lambda: defaultdict(list))
    for name, c in ctxs.items():
        crit = {"SC": c.TL, "BC": c.TB, "MC": c.K, "MC-sel": c.K[:, np.isin(c.ops, list(SELECTIVE))]}
        r = defaultdict(list)
        for _ in range(reps):
            for cn, cover in crit.items():
                S = greedy_adequate(cover, RNG)
                st, br, ms, fd = c.metrics(S)
                r[cn].append((len(S), st, br, ms, fd))
                perfault[name][cn].append(c.F[S].any(0))
                # size-matched random baseline
                R = RNG.choice(c.T, size=len(S), replace=False)
                r["RND~" + cn].append((len(S), *c.metrics(R)))
                perfault[name]["RND~" + cn].append(c.F[R].any(0))
        res[name] = {k: np.array(v).mean(0).tolist() for k, v in r.items()}
        res[name]["_fd_samples"] = {k: np.array(v)[:, 4].tolist() for k, v in r.items()}
    pf = {}
    for name, d in perfault.items():
        pf[name] = {k: np.array(v).mean(0).tolist() for k, v in d.items()}
    return res, pf


# ----------------------------------------------------------------------- RQ4
def a12(x, y):
    x, y = np.asarray(x), np.asarray(y)
    gt = (x[:, None] > y[None, :]).sum()
    eq = (x[:, None] == y[None, :]).sum()
    return float((gt + 0.5 * eq) / (len(x) * len(y)))


def rq4(ctxs, reps=200, per_func=8):
    res = {}
    for name, c in ctxs.items():
        funcs = sorted(set(c.func))
        r = {}
        for strat in ("RAND", "BVA", "ART"):
            rows = []
            for _ in range(reps):
                S = []
                for f in funcs:
                    idx = np.nonzero((c.origin == strat) & (c.func == f))[0]
                    S.extend(RNG.choice(idx, size=min(per_func, len(idx)), replace=False))
                rows.append(c.metrics(np.array(S)))
            r[strat] = np.array(rows)
        res[name] = {
            "mean": {s: v.mean(0).tolist() for s, v in r.items()},
            "A12_BVA_vs_RAND": [a12(r["BVA"][:, k], r["RAND"][:, k]) for k in range(4)],
            "A12_ART_vs_RAND": [a12(r["ART"][:, k], r["RAND"][:, k]) for k in range(4)],
            "p_BVA_vs_RAND_FD": float(stats.mannwhitneyu(r["BVA"][:, 3], r["RAND"][:, 3]).pvalue),
            "p_ART_vs_RAND_FD": float(stats.mannwhitneyu(r["ART"][:, 3], r["RAND"][:, 3]).pvalue),
            "p_BVA_vs_RAND_MS": float(stats.mannwhitneyu(r["BVA"][:, 2], r["RAND"][:, 2]).pvalue),
            "p_ART_vs_RAND_MS": float(stats.mannwhitneyu(r["ART"][:, 2], r["RAND"][:, 2]).pvalue),
        }
    return res


# ----------------------------------------------------------------------- RQ5
def dominator_count(K):
    """Number of dominator (minimal) mutants under dynamic subsumption over the pool:
    keep one representative per kill-set equivalence class, then drop classes whose
    kill set strictly contains another class's kill set."""
    cols = {}
    for j in range(K.shape[1]):
        cols.setdefault(K[:, j].tobytes(), j)
    reps = list(cols.values())
    sets = [K[:, j] for j in reps]
    dom = []
    for a, sa in enumerate(sets):
        subsumed = False
        for b, sb in enumerate(sets):
            if a != b and (sb & ~sa).sum() == 0 and sb.sum() < sa.sum():
                subsumed = True
                break
        if not subsumed:
            dom.append(reps[a])
    return len(reps), dom


def rq5(data, ctxs):
    ops = defaultdict(lambda: defaultdict(float))
    cost, dom_info, coupling = {}, {}, {}
    for name, d in data.items():
        c = ctxs[name]
        for m, t in zip(d.mutants, d.tce):
            ops[m.operator]["generated"] += 1
            ops[m.operator]["tce_equiv_dup"] += t != "ok"
        kill_ok = d.killable
        for i in np.nonzero(kill_ok)[0]:
            o = d.mutants[i].operator
            ops[o]["killable"] += 1
            ops[o]["kill_rate_sum"] += d.kill[i].mean()
        nclass, dom = dominator_count(c.K)
        dom_ops = defaultdict(int)
        for j in dom:
            dom_ops[c.ops[j]] += 1
        for o, v in dom_ops.items():
            ops[o]["dominator"] += v
        dom_info[name] = {"killable": int(c.K.shape[1]), "classes": nclass, "dominators": len(dom)}
        # coupling: fault f coupled to mutant m iff 0 < kill(m) subset of detect(f)
        cp = {}
        for fi, fid in enumerate(c.fault_ids):
            det = c.F[:, fi]
            sub = ((c.K & ~det[:, None]).sum(0) == 0) & c.K.any(0)
            cp[fid] = sorted(set(c.ops[sub].tolist()))
        coupling[name] = cp
        ok = sum(t == "ok" for t in d.tce)
        cost[name] = {
            "mutants": len(d.mutants), "tce_equivalent": d.tce.count("equivalent"),
            "tce_duplicate": d.tce.count("duplicate"), "executed_mutants": ok,
            "survived": int(ok - kill_ok.sum()),
            "execs_selected": d.executions, "execs_full": ok * len(d.tests),
            "time_s": d.mutant_time, "selection_check": d.selection_check,
            "tests": len(d.tests), "loc": d.loc, "stmts": len(d.stmt_lines),
            "decisions": d.n_decisions, "funcs": len(set(t.func for t in d.tests)),
            "faults": len(d.faults), "faults_valid": int(d.valid_faults.sum()),
        }
    return {k: dict(v) for k, v in ops.items()}, cost, dom_info, coupling


def main():
    data = load()
    ctxs = {n: Ctx(d) for n, d in data.items()}
    r12, scatter = rq1_rq2(ctxs)
    r3, pf = rq3(ctxs)
    r4 = rq4(ctxs)
    ops, cost, dom, coup = rq5(data, ctxs)
    fault_meta = {n: [(f[0], f[1], f[2], bool(v)) for f, v in zip(d.faults, d.valid_faults)] for n, d in data.items()}
    json.dump({"rq12": r12, "rq3": r3, "rq3_perfault": pf, "rq4": r4, "ops": ops, "cost": cost,
               "dominators": dom, "coupling": coup, "fault_meta": fault_meta, "scatter10": scatter},
              open(OUT / "results.json", "w"), indent=1, default=float)
    print("wrote results.json")


if __name__ == "__main__":
    main()
