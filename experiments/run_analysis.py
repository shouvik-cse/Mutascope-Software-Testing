"""Stage 1: build test pools, coverage, mutant and fault kill matrices for all subjects."""
import multiprocessing as mp
import pathlib
import pickle
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
OUT = pathlib.Path(__file__).resolve().parents[1] / "results" / "raw"
PER_STRATEGY = 100


def work(name):
    from mutascope.engine import analyse
    d = analyse(name, per_strategy=PER_STRATEGY, seed=7)
    with open(OUT / f"{name}.pkl", "wb") as f:
        pickle.dump(d, f)
    return name


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    import subjects.specs as S
    names = sys.argv[1:] or list(S.SPECS)
    with mp.Pool(2) as pool:
        for n in pool.imap_unordered(work, names):
            print("done", n, flush=True)
