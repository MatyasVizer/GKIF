"""Errors that stollen writes to the log."""


class Problem(Exception):
    """An error with a code."""


def out_of_time(delivery: str, elapsed: str) -> Problem:
    return Problem(f"STOCK-504: delivery {delivery} was not booked in, stopped after {elapsed}")


def not_accepted(delivery: str, ingredient: str) -> Problem:
    return Problem(f"STOCK-422: delivery {delivery} has no lot number for {ingredient}")
