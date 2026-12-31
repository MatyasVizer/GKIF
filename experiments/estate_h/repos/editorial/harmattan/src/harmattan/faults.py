"""What can go wrong in harmattan, with the code that ends up in the log."""


class Fault(Exception):
    pass


def waited_too_long(transcript, elapsed):
    return Fault(f"TXT2402: transcript {transcript} was not finished, waited {elapsed}")


def refused(transcript, limit):
    return Fault(f"TXT2411: transcript {transcript} has more than {limit} unknown words")
