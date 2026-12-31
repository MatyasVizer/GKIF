"""What can go wrong in tramontana, with the code that ends up in the log."""


class Fault(Exception):
    pass


def waited_too_long(recording, elapsed):
    return Fault(f"REC2203: recording {recording} could not be loaded, waited {elapsed}")


def refused(recording):
    return Fault(f"REC2217: recording {recording} has no publisher and may not be played")
