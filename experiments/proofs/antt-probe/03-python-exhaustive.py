"""The finite laws checked by trying every case, standard library only."""
import itertools, time
N, S, C, B = 0, 1, 2, 3            # two bits: support, contradiction
combine = lambda a, b: a | b
leq = lambda a, b: a & ~b == 0
t = time.perf_counter()
V = (N, S, C, B); n = 0
for a, b, c in itertools.product(V, repeat=3):
    assert combine(combine(a, b), c) == combine(a, combine(b, c)); n += 1
    assert not (leq(a, c) and leq(b, c)) or leq(combine(a, b), c); n += 1
for a, b in itertools.product(V, repeat=2):
    assert combine(a, b) == combine(b, a) and leq(a, combine(a, b)); n += 2
for a in V:
    assert combine(a, a) == a; n += 1
print(n, "cases,", round((time.perf_counter() - t) * 1e6), "microseconds")
