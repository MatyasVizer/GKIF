"""Errors that pretzel writes to the log."""


class Problem(Exception):
    """An error with a code."""


def out_of_time(oven: str, elapsed: str) -> Problem:
    return Problem(f"OVEN-504: oven {oven} kept silent, round stopped after {elapsed}")


def not_accepted(oven: str, temperature: str) -> Problem:
    return Problem(f"OVEN-416: oven {oven} reports {temperature}, which no oven reaches")
