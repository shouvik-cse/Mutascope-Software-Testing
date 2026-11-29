"""Test execution with a regression (differential) oracle and wall-clock timeouts."""
from __future__ import annotations

import copy
import signal
from dataclasses import dataclass


@dataclass(frozen=True)
class TestCase:
    __test__ = False  # not a pytest class
    tid: int
    func: str
    args: tuple
    origin: str  # generation strategy that produced it

    def __repr__(self) -> str:  # compact, used in reports
        return f"{self.func}{self.args!r}"


class _Timeout(BaseException):
    """Raised by the alarm handler; BaseException so `except Exception` in a
    mutant cannot swallow it."""


def _alarm(signum, frame):
    raise _Timeout()


signal.signal(signal.SIGALRM, _alarm)

TIMEOUT_S = 0.03


def run_one(ns: dict, t: TestCase, timeout: float = TIMEOUT_S) -> tuple:
    """Execute one test and return a hashable outcome.

    Outcome = ('ok', repr(return value), repr(arguments after the call)) so that
    in-place side effects on mutable arguments are observed, or ('exc', type) or
    ('timeout',).
    """
    fn = ns.get(t.func)
    if fn is None:
        return ("missing",)
    args = copy.deepcopy(t.args)
    signal.setitimer(signal.ITIMER_REAL, timeout)
    try:
        res = fn(*args)
        out = ("ok", repr(res), repr(args))
    except _Timeout:
        out = ("timeout",)
    except RecursionError:
        out = ("exc", "RecursionError")
    except Exception as e:  # noqa: BLE001 - any failure is an observable outcome
        out = ("exc", type(e).__name__)
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
    if out[0] == "ok" and len(out[1]) > 20000:  # runaway outputs from mutants
        out = ("ok", out[1][:20000] + "...", out[2][:2000])
    return out


def load_code(code) -> dict:
    ns: dict = {"__name__": "ms_subject"}
    signal.setitimer(signal.ITIMER_REAL, 1.0)
    try:
        exec(code, ns)
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
    return ns
