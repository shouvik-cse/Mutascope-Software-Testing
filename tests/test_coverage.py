from mutascope import coverage as cov
from mutascope.executor import TestCase, load_code, run_one

SRC = '''
def g(n):
    total = 0
    for i in range(n):
        if i % 2:
            total += i
    return total if total > 3 else -total
'''


def _run(args):
    inst = cov.instrument(SRC, "<cov>")
    ns, rec = cov.load_instrumented(inst)
    rec.start()
    try:
        ns["g"](*args)
    finally:
        rec.stop()
    return inst, rec


def test_decisions_found():
    inst, _ = _run((0,))
    kinds = sorted(k for k, _ in inst.decisions.values())
    assert kinds == ["for", "if", "ifexp"]


def test_loop_not_entered_records_false():
    inst, rec = _run((0,))
    did = next(i for i, (k, _) in inst.decisions.items() if k == "for")
    assert (did, False) in rec.branches and (did, True) not in rec.branches


def test_full_branch_coverage_with_two_inputs():
    inst, r1 = _run((0,))
    _, r2 = _run((6,))
    assert len(r1.branches | r2.branches) == inst.n_branches


def test_statement_lines():
    inst, rec = _run((6,))
    assert inst.stmt_lines <= rec.lines | inst.stmt_lines
    assert rec.lines & inst.stmt_lines == inst.stmt_lines


def test_timeout_is_an_outcome():
    ns = load_code(compile("def h():\n    while True:\n        pass\n", "<h>", "exec"))
    assert run_one(ns, TestCase(0, "h", (), "RAND"), timeout=0.01) == ("timeout",)
