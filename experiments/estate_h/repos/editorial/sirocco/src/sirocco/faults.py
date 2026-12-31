"""What can go wrong in sirocco, with the code that ends up in the log."""


class Fault(Exception):
    pass


def waited_too_long(programme, elapsed):
    return Fault(f"PRG2106: programme {programme} was not saved, waited {elapsed}")


def refused(programme, other, station):
    return Fault(f"PRG2118: programme {programme} overlaps with {other} on station {station}")
