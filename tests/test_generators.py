import random

from mutascope.generators import Int, IntList, generate


def test_strategies_respect_domains():
    doms = [Int(0, 10), IntList(4, -3, 3, sorted_=True)]
    for s in ("RAND", "BVA", "ART"):
        for a, xs in generate(doms, 50, s, random.Random(1)):
            assert 0 <= a <= 10 and xs == sorted(xs) and len(xs) <= 4


def test_bva_hits_boundaries_more_than_random():
    d = [Int(-1000, 1000)]
    b = sum(a in (-1000, 1000, 0) for (a,) in generate(d, 300, "BVA", random.Random(2)))
    r = sum(a in (-1000, 1000, 0) for (a,) in generate(d, 300, "RAND", random.Random(2)))
    assert b > 10 * max(1, r)


def test_art_spreads_inputs():
    d = [Int(0, 1000)]
    art = sorted(a for (a,) in generate(d, 10, "ART", random.Random(3)))
    gaps = [y - x for x, y in zip(art, art[1:])]
    assert max(gaps) < 400
