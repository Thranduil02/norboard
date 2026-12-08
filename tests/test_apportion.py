import math

from norboard import apportion as AP


def test_minimum_one_and_total():
    base = {'A': 1000.0, 'B': 10.0, 'C': 500.0}
    for m in ('webster', 'huntington_hill'):
        a = AP.apportion(base, 10, m)
        assert sum(a.values()) == 10 and min(a.values()) >= 1


def test_huntington_hill_priority_values():
    # B's second seat has priority 300/sqrt(2) = 212.1 > A's third 500/sqrt(6) = 204.1
    a = AP.huntington_hill({'A': 500.0, 'B': 300.0}, 4)
    assert a == {'A': 2, 'B': 2}
    assert 300 / math.sqrt(2) > 500 / math.sqrt(6)


def test_webster_divisors():
    # Webster: A 2nd seat 600/1.5 = 400 beats B 2nd seat 500/1.5 = 333; then B (333) beats A 3rd (240)
    assert AP.webster({'A': 600.0, 'B': 500.0}, 4) == {'A': 2, 'B': 2}
