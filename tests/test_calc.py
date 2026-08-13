import pytest

from fixtureapp.calc import add, clamp, is_even, mul


def test_add() -> None:
    assert add(2, 3) == 5
    assert add(-1, 1) == 0
    assert add(0.5, 0.25) == 0.75


def test_mul() -> None:
    assert mul(3, 4) == 12
    assert mul(-2, 5) == -10
    assert mul(7, 0) == 0
    assert mul(1, 9) == 9


def test_clamp_inside() -> None:
    assert clamp(5, 0, 10) == 5


def test_clamp_edges() -> None:
    assert clamp(0, 0, 10) == 0
    assert clamp(10, 0, 10) == 10


def test_clamp_below_and_above() -> None:
    assert clamp(-3, 0, 10) == 0
    assert clamp(42, 0, 10) == 10


def test_clamp_bad_bounds() -> None:
    # match= pins the message so a mutated error string is a killed mutant,
    # not a survivor.
    with pytest.raises(ValueError, match=r"clamp: lo 10 > hi 0"):
        clamp(1, 10, 0)


def test_clamp_degenerate_range_is_valid() -> None:
    # lo == hi must NOT raise — kills the `lo > hi` -> `lo >= hi` mutant.
    assert clamp(7, 5, 5) == 5
    assert clamp(5, 5, 5) == 5


def test_is_even() -> None:
    assert is_even(2)
    assert is_even(0)
    assert not is_even(3)
    assert not is_even(-1)
    assert is_even(-4)
