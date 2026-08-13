"""Pure functions for the gate suite to chew on.

This repo exists to validate the factory's gate engine (Phase 3): the
planted-regression and weakened-assertion tests break THESE functions.
Coverage and mutation gates target this module only — app.py is exercised
by the smoke gate instead.
"""


def add(a: float, b: float) -> float:
    return a + b


def mul(a: float, b: float) -> float:
    return a * b


def clamp(x: float, lo: float, hi: float) -> float:
    if lo > hi:
        raise ValueError(f"clamp: lo {lo} > hi {hi}")
    if x < lo:
        return lo
    if x > hi:
        return hi
    return x


def is_even(n: int) -> bool:
    return n % 2 == 0
