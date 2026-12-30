"""Module template — copy, rename, cite your standard, add tests + Help article.

Public API contract: pure functions, explicit units in parameter names,
ValueError on invalid input, no I/O. Cross-module effects via main.emit() only.
"""
from __future__ import annotations


def compute_example(rate: float, years: int) -> float:
    """Replace with the cited formula, e.g. capital recovery factor."""
    if years <= 0:
        raise ValueError("years must be positive")
    if abs(rate) < 1e-12:
        return 1.0 / years
    return rate * (1 + rate) ** years / ((1 + rate) ** years - 1)
