"""What can go wrong in ostro, with the code that ends up in the log."""


class Fault(Exception):
    pass


def waited_too_long(episode, elapsed):
    return Fault(f"EPI2309: episode {episode} was not published, waited {elapsed}")


def refused(episode, position):
    return Fault(f"EPI2322: episode {episode} still has music in it at {position}")
