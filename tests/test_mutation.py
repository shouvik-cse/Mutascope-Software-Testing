"""Self-tests for MutaScope (the tool is itself quality-assured)."""
import ast

from mutascope.mutation import OPERATORS, compile_mutant, enumerate_sites, mutant_source

SRC = '''
def f(a, b):
    """doc"""
    x = a + 1
    if a < b and b > 0:
        return x
    for i in range(3):
        if i == 2:
            break
    return -1
'''


def test_all_sites_compile_and_differ():
    sites = enumerate_sites(SRC)
    assert sites
    for m in sites:
        assert m.operator in OPERATORS
        compile_mutant(SRC, m, "<t>")
        assert mutant_source(SRC, m) != ast.unparse(ast.parse(SRC))


def test_expected_operators_present():
    ops = {m.operator for m in enumerate_sites(SRC)}
    assert {"AOR", "ROR", "COR", "CNG", "CRP", "SDL", "RVR", "BCR"} <= ops


def test_docstring_not_mutated():
    assert not any("doc" in m.description for m in enumerate_sites(SRC))


def test_ror_variant_semantics():
    m = next(m for m in enumerate_sites(SRC) if m.operator == "ROR" and m.description == "< -> <=")
    ns = {}
    exec(compile_mutant(SRC, m, "<t>"), ns)
    assert ns["f"](2, 2) == 3        # original returns -1 for f(2, 2)


def test_line_numbers_preserved():
    for m in enumerate_sites(SRC):
        assert m.lineno > 1
