"""Errors that focaccia writes to the log."""


class Problem(Exception):
    """An error with a code."""


def out_of_time(plan: str, elapsed: str) -> Problem:
    return Problem(f"PLAN-504: plan {plan} was not worked out, stopped after {elapsed}")


def not_accepted(plan: str, oven: str) -> Problem:
    return Problem(f"PLAN-409: plan {plan} needs oven {oven}, which is out of use")
