"""AST-based mutant generation with nine classical mutation operators.

Operators (names follow the mutation-testing literature):
  AOR  arithmetic operator replacement         a + b  ->  a - b, a * b, ...
  AUG  augmented-assignment replacement         x += 1 ->  x -= 1, ...
  ROR  relational operator replacement          a < b  ->  a <= b, a > b, ...
  COR  conditional (logical) operator replacement   a and b -> a or b
  CNG  condition negation                        if c:  ->  if not (c):
  CRP  constant replacement                      k -> k+1, k-1, 0/1 ; True<->False ; "s" -> ""
  SDL  statement deletion                        x = e  ->  pass
  RVR  return value replacement                  return e -> return None
  BCR  break/continue replacement                break <-> continue

Mutation sites are restricted to function bodies.  Each mutant is compiled
directly from the mutated AST so that line numbers are preserved, which lets us
use statement coverage to skip tests that never reach the mutated line.
"""
from __future__ import annotations

import ast
import copy
from dataclasses import dataclass

OPERATORS = ["AOR", "AUG", "ROR", "COR", "CNG", "CRP", "SDL", "RVR", "BCR"]

_ARITH = [ast.Add, ast.Sub, ast.Mult, ast.FloorDiv, ast.Mod]
_REL = [ast.Lt, ast.LtE, ast.Gt, ast.GtE, ast.Eq, ast.NotEq]
_SYM = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*", ast.FloorDiv: "//", ast.Mod: "%",
        ast.Div: "/", ast.Lt: "<", ast.LtE: "<=", ast.Gt: ">", ast.GtE: ">=",
        ast.Eq: "==", ast.NotEq: "!=", ast.In: "in", ast.NotIn: "not in",
        ast.And: "and", ast.Or: "or"}


@dataclass(frozen=True)
class Mutant:
    mid: int
    operator: str
    lineno: int
    node_index: int
    variant: object
    description: str


def _function_nodes(tree: ast.Module) -> set[int]:
    """ids of nodes lying inside function bodies (not the def itself)."""
    inside: set[int] = set()
    for fn in ast.walk(tree):
        if isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for stmt in fn.body:
                for n in ast.walk(stmt):
                    inside.add(id(n))
    return inside


def _raise_nodes(tree: ast.Module) -> set[int]:
    out: set[int] = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Raise):
            for m in ast.walk(n):
                out.add(id(m))
    return out


def _is_docstring(stmt: ast.stmt) -> bool:
    return (isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant)
            and isinstance(stmt.value.value, str))


def enumerate_sites(source: str) -> list[Mutant]:
    tree = ast.parse(source)
    inside = _function_nodes(tree)
    in_raise = _raise_nodes(tree)
    for n in ast.walk(tree):  # docstrings are not program behaviour
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.body and _is_docstring(n.body[0]):
            in_raise.add(id(n.body[0].value))
    sites: list[Mutant] = []

    def add(op, node, idx, variant, desc):
        sites.append(Mutant(len(sites), op, getattr(node, "lineno", 0), idx, variant, desc))

    for idx, node in enumerate(ast.walk(tree)):
        if id(node) not in inside:
            continue
        if isinstance(node, ast.BinOp) and type(node.op) in _ARITH + [ast.Div]:
            for new in _ARITH:
                if new is not type(node.op):
                    add("AOR", node, idx, new.__name__, f"{_SYM[type(node.op)]} -> {_SYM[new]}")
        elif isinstance(node, ast.AugAssign) and type(node.op) in _ARITH:
            for new in _ARITH:
                if new is not type(node.op):
                    add("AUG", node, idx, new.__name__, f"{_SYM[type(node.op)]}= -> {_SYM[new]}=")
        elif isinstance(node, ast.Compare) and len(node.ops) == 1:
            op = type(node.ops[0])
            if op in _REL:
                for new in _REL:
                    if new is not op:
                        add("ROR", node, idx, new.__name__, f"{_SYM[op]} -> {_SYM[new]}")
            elif op in (ast.In, ast.NotIn):
                new = ast.NotIn if op is ast.In else ast.In
                add("ROR", node, idx, new.__name__, f"{_SYM[op]} -> {_SYM[new]}")
        elif isinstance(node, ast.BoolOp):
            new = ast.Or if isinstance(node.op, ast.And) else ast.And
            add("COR", node, idx, new.__name__, f"{_SYM[type(node.op)]} -> {_SYM[new]}")
        elif isinstance(node, ast.Constant) and id(node) not in in_raise:
            v = node.value
            if isinstance(v, bool):
                add("CRP", node, idx, not v, f"{v} -> {not v}")
            elif isinstance(v, int):
                cands = [v + 1, v - 1, 0 if v != 0 else 1]
                for c in dict.fromkeys(cands):
                    if c != v:
                        add("CRP", node, idx, c, f"{v} -> {c}")
            elif isinstance(v, str) and v:
                add("CRP", node, idx, "", f"{v!r} -> ''")

        if isinstance(node, (ast.If, ast.While, ast.IfExp)):
            add("CNG", node, idx, None, "negate condition")
        if isinstance(node, (ast.Assign, ast.AugAssign, ast.AnnAssign)) or (
                isinstance(node, ast.Expr) and not _is_docstring(node)):
            add("SDL", node, idx, None, "delete statement")
        if isinstance(node, ast.Return) and node.value is not None and not (
                isinstance(node.value, ast.Constant) and node.value.value is None):
            add("RVR", node, idx, None, "return None")
        if isinstance(node, (ast.Break, ast.Continue)):
            add("BCR", node, idx, None, "break <-> continue")
    return sites


def _parents(tree: ast.AST) -> dict[int, tuple[ast.AST, str, int | None]]:
    out = {}
    for parent in ast.walk(tree):
        for fname, value in ast.iter_fields(parent):
            if isinstance(value, list):
                for i, child in enumerate(value):
                    if isinstance(child, ast.AST):
                        out[id(child)] = (parent, fname, i)
            elif isinstance(value, ast.AST):
                out[id(value)] = (parent, fname, None)
    return out


def _replace(parents, node, new):
    parent, fname, i = parents[id(node)]
    ast.copy_location(new, node)
    if i is None:
        setattr(parent, fname, new)
    else:
        getattr(parent, fname)[i] = new


def mutate_tree(source: str, m: Mutant) -> ast.Module:
    tree = ast.parse(source)
    node = list(ast.walk(tree))[m.node_index]
    if m.operator in ("AOR", "AUG"):
        node.op = getattr(ast, m.variant)()
    elif m.operator == "ROR":
        node.ops[0] = getattr(ast, m.variant)()
    elif m.operator == "COR":
        node.op = getattr(ast, m.variant)()
    elif m.operator == "CRP":
        node.value = m.variant
    elif m.operator == "CNG":
        node.test = ast.copy_location(ast.UnaryOp(ast.Not(), node.test), node.test)
    elif m.operator == "SDL":
        _replace(_parents(tree), node, ast.Pass())
    elif m.operator == "RVR":
        node.value = ast.copy_location(ast.Constant(None), node.value)
    elif m.operator == "BCR":
        _replace(_parents(tree), node, ast.Continue() if isinstance(node, ast.Break) else ast.Break())
    else:  # pragma: no cover
        raise ValueError(m.operator)
    ast.fix_missing_locations(tree)
    return tree


def compile_mutant(source: str, m: Mutant, filename: str):
    return compile(mutate_tree(source, m), filename, "exec")


def mutant_source(source: str, m: Mutant) -> str:
    return ast.unparse(mutate_tree(source, m))


# ---------------------------------------------------------------------------
# Trivial Compiler Equivalence (TCE): mutants whose compiled bytecode is
# identical to the original are equivalent; identical to another mutant are
# duplicates.
# ---------------------------------------------------------------------------

def _code_sig(code) -> tuple:
    consts = tuple(_code_sig(c) if hasattr(c, "co_code") else (type(c).__name__, repr(c))
                   for c in code.co_consts)
    return (code.co_name, code.co_code, consts, code.co_names, code.co_varnames)


def bytecode_signature(code) -> tuple:
    return _code_sig(code)
