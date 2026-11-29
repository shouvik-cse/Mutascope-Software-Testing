"""Statement and decision (branch) coverage measurement, written from scratch.

Statement coverage is collected with ``sys.settrace`` line events restricted to
the subject module.  Decision coverage is collected by AST instrumentation:
every ``if``/``elif``/``while`` test and every conditional expression is wrapped
in a probe call that records the boolean outcome, and every ``for`` iterable is
wrapped in a generator that records whether the loop body was entered (True)
or skipped (False).  Each decision therefore has exactly two outcomes.
"""
from __future__ import annotations

import ast
import sys
from dataclasses import dataclass, field

PROBE = "__ms_dec__"
LOOP = "__ms_loop__"


def executable_lines(tree: ast.Module) -> set[int]:
    """Line numbers of statements inside function bodies (docstrings excluded)."""
    lines: set[int] = set()
    for fn in ast.walk(tree):
        if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        for node in ast.walk(fn):
            if node is fn or not isinstance(node, ast.stmt):
                continue
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                continue
            if (isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant)
                    and isinstance(node.value.value, str)):
                continue  # docstring
            lines.add(node.lineno)
    return lines


class _DecisionInstrumenter(ast.NodeTransformer):
    def __init__(self) -> None:
        self.decisions: dict[int, tuple[str, int]] = {}  # id -> (kind, line)

    def _new(self, kind: str, node: ast.AST) -> int:
        did = len(self.decisions)
        self.decisions[did] = (kind, node.lineno)
        return did

    def _wrap(self, did: int, expr: ast.expr) -> ast.expr:
        call = ast.Call(func=ast.Name(PROBE, ast.Load()),
                        args=[ast.Constant(did), expr], keywords=[])
        return ast.copy_location(call, expr)

    def visit_If(self, node: ast.If):
        self.generic_visit(node)
        node.test = self._wrap(self._new("if", node), node.test)
        return node

    def visit_While(self, node: ast.While):
        self.generic_visit(node)
        node.test = self._wrap(self._new("while", node), node.test)
        return node

    def visit_IfExp(self, node: ast.IfExp):
        self.generic_visit(node)
        node.test = self._wrap(self._new("ifexp", node), node.test)
        return node

    def visit_For(self, node: ast.For):
        self.generic_visit(node)
        did = self._new("for", node)
        call = ast.Call(func=ast.Name(LOOP, ast.Load()),
                        args=[ast.Constant(did), node.iter], keywords=[])
        node.iter = ast.copy_location(call, node.iter)
        return node


@dataclass
class Instrumented:
    code: object
    decisions: dict[int, tuple[str, int]]
    stmt_lines: set[int]
    filename: str

    @property
    def n_branches(self) -> int:
        return 2 * len(self.decisions)


def instrument(source: str, filename: str) -> Instrumented:
    tree = ast.parse(source)
    lines = executable_lines(tree)
    inst = _DecisionInstrumenter()
    tree = inst.visit(tree)
    ast.fix_missing_locations(tree)
    code = compile(tree, filename, "exec")
    return Instrumented(code, inst.decisions, lines, filename)


@dataclass
class CoverageRecorder:
    filename: str
    lines: set[int] = field(default_factory=set)
    branches: set[tuple[int, bool]] = field(default_factory=set)

    def probe(self, did, value):
        self.branches.add((did, bool(value)))
        return value

    def loop(self, did, iterable):
        entered = False
        for item in iterable:
            if not entered:
                entered = True
                self.branches.add((did, True))
            yield item
        if not entered:
            self.branches.add((did, False))

    def reset(self) -> None:
        self.lines = set()
        self.branches = set()

    # settrace machinery -------------------------------------------------
    def _local(self, frame, event, arg):
        if event == "line":
            self.lines.add(frame.f_lineno)
        return self._local

    def _global(self, frame, event, arg):
        if frame.f_code.co_filename == self.filename:
            return self._local
        return None

    def start(self) -> None:
        sys.settrace(self._global)

    def stop(self) -> None:
        sys.settrace(None)


def load_instrumented(inst: Instrumented) -> tuple[dict, CoverageRecorder]:
    rec = CoverageRecorder(inst.filename)
    ns: dict = {"__name__": "ms_subject", PROBE: rec.probe, LOOP: rec.loop}
    exec(inst.code, ns)
    return ns, rec
