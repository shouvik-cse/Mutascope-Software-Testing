"""Command-line report:  python -m mutascope <subject> [--per-strategy N]

Prints coverage, mutation score and surviving mutants for the full test pool of a
subject in subjects/, i.e. the information a developer would act on.
"""
import argparse

from .engine import analyse
from .mutation import mutant_source


def main():
    ap = argparse.ArgumentParser(prog="mutascope")
    ap.add_argument("subject")
    ap.add_argument("--per-strategy", type=int, default=30)
    ap.add_argument("--show-survivors", type=int, default=10)
    a = ap.parse_args()
    d = analyse(a.subject, per_strategy=a.per_strategy, verbose=False)
    ok = [i for i, t in enumerate(d.tce) if t == "ok"]
    killed = d.kill.any(axis=1)
    print(f"Subject           : {d.name} ({d.loc} LOC, {len(set(t.func for t in d.tests))} functions)")
    print(f"Tests in pool     : {len(d.tests)}")
    print(f"Statement coverage: {d.test_lines.any(0).mean():.1%}")
    print(f"Branch coverage   : {d.test_branches.any(0).mean():.1%}")
    print(f"Mutants           : {len(d.mutants)} generated, {len(d.mutants) - len(ok)} removed by TCE")
    print(f"Mutation score    : {killed[ok].mean():.1%} (raw, survivors may be equivalent)")
    surv = [i for i in ok if not killed[i]]
    print(f"Surviving mutants : {len(surv)}")
    for i in surv[: a.show_survivors]:
        m = d.mutants[i]
        print(f"  #{m.mid:<4} {m.operator} line {m.lineno:<3} {m.description}")
    print(f"Seeded faults detected by pool: {int(d.valid_faults.sum())}/{len(d.faults)}")


if __name__ == "__main__":
    main()
