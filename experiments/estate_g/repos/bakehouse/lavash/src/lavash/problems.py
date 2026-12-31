"""Errors that lavash writes to the log."""


class Problem(Exception):
    """An error with a code."""


def out_of_time(recipe: str, elapsed: str) -> Problem:
    return Problem(f"RECIPE-504: recipe {recipe} could not be opened, stopped after {elapsed}")


def not_accepted(recipe: str, taster: str) -> Problem:
    return Problem(f"RECIPE-423: recipe {recipe} is being tasted and is locked by {taster}")
