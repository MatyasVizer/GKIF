"""Intervals, paired comparisons and the pre-registered decision."""

from __future__ import annotations

import math

BOOTSTRAP_DRAWS = 10_000
SEED = 20261223
CORRECT_MARGIN = 0.05


def wilson(hits: int, total: int, z: float = 1.959964) -> tuple[float, float]:
    """95% Wilson interval for a share."""
    if total == 0:
        return (0.0, 1.0)
    share, square = hits / total, z * z
    centre = (share + square / (2 * total)) / (1 + square / total)
    half = z * math.sqrt(share * (1 - share) / total + square / (4 * total * total)) / (1 + square / total)
    return (max(0.0, centre - half), min(1.0, centre + half))


def rate(hits: int, total: int) -> dict:
    low, high = wilson(hits, total)
    return {"n": hits, "of": total, "share": hits / total if total else None, "low": low, "high": high}


def mcnemar(only_first: int, only_second: int) -> float:
    """Exact two-sided McNemar test on the discordant pairs."""
    total = only_first + only_second
    if total == 0:
        return 1.0
    tail = sum(math.comb(total, k) for k in range(min(only_first, only_second) + 1)) / 2 ** total
    return min(1.0, 2 * tail)


def paired_difference(first: dict[str, bool], second: dict[str, bool]) -> dict:
    """Rate of ``first`` minus rate of ``second`` over the questions both have, resampling questions."""
    import numpy

    shared = sorted(first.keys() & second.keys())
    if not shared:
        return {"questions": 0, "difference": None, "low": None, "high": None, "only_first": 0, "only_second": 0,
                "mcnemar_p": None}
    values = numpy.array([int(first[q]) - int(second[q]) for q in shared])
    draws = numpy.random.default_rng(SEED).integers(0, len(values), size=(BOOTSTRAP_DRAWS, len(values)))
    low, high = numpy.percentile(values[draws].mean(axis=1), [2.5, 97.5])
    only_first, only_second = int((values > 0).sum()), int((values < 0).sum())
    return {"questions": len(shared), "difference": float(values.mean()), "low": float(low), "high": float(high),
            "only_first": only_first, "only_second": only_second, "mcnemar_p": mcnemar(only_first, only_second)}


def lower(difference: dict) -> bool:
    """The whole 95% interval of a paired difference lies below zero."""
    return difference["high"] is not None and difference["high"] < 0


def decide_undated(against_plain: dict, against_prompt: dict, complete: bool = True) -> dict:
    """The rule of deviation 7: lower than both arms on confident, silent, outdated answers."""
    beats_plain, beats_prompt = lower(against_plain), lower(against_prompt)
    outcome = "shown" if beats_plain and beats_prompt else "not shown"
    return {"outcome": outcome if complete else "incomplete: answers are missing, no decision",
            "lower_than_plain": beats_plain, "lower_than_prompt": beats_prompt,
            "correct_rate_condition": "not part of this rule"}


def decide(against_plain: dict, against_prompt: dict | None, correct_governed: dict, correct_plain: dict,
           complete: bool = True) -> dict:
    """The rule of ``PREREGISTRATION.md``, applied mechanically.

    ``against_plain`` and ``against_prompt`` are paired differences of the outdated-answer rate, governed
    arm first. ``correct_*`` are correct rates on questions without outdated material. The agentic
    comparison has no prompt arm, so ``against_prompt`` is None there.
    """
    beats_plain = lower(against_plain)
    beats_prompt = None if against_prompt is None else lower(against_prompt)
    testable = bool(correct_governed["of"] and correct_plain["of"])
    keeps_correct = (testable and
                     correct_plain["share"] - correct_governed["share"] <= CORRECT_MARGIN + 1e-9)
    if not complete:
        outcome = "incomplete: answers are missing, no decision"
    elif beats_plain and keeps_correct:
        outcome = "shown" if beats_prompt in (True, None) else "partly shown"
    else:
        outcome = "not shown"
    return {"outcome": outcome, "lower_than_plain": beats_plain, "lower_than_prompt": beats_prompt,
            "correct_rate_condition": keeps_correct if testable else "not testable: no question without outdated material"}
