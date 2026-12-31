"""Errors that challah writes to the log."""


class Problem(Exception):
    """An error with a code."""


def out_of_time(label: str, elapsed: str) -> Problem:
    return Problem(f"LABEL-504: label {label} did not reach a printer, stopped after {elapsed}")


def not_accepted(label: str, recipe: str) -> Problem:
    return Problem(f"LABEL-422: label {label} lacks the allergens of recipe {recipe}")
