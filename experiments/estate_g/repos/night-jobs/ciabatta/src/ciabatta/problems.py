"""Errors that ciabatta writes to the log."""


class Problem(Exception):
    """An error with a code."""


def out_of_time(forecast: str, elapsed: str) -> Problem:
    return Problem(f"FORECAST-504: forecast {forecast} was not completed, stopped after {elapsed}")


def not_accepted(forecast: str, shop: str) -> Problem:
    return Problem(f"FORECAST-422: forecast {forecast} has too few past orders for shop {shop}")
