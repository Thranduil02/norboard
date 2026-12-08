import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
from norboard.alaska import tabulate

def test_majority_first_round():
    r = tabulate([[1], [1], [2]], [1, 1, 1]); assert len(r) == 1 and r[0] == {1: 2, 2: 1}

def test_transfer_and_weights():
    b = [[1], [2], [3, 2]]
    r = tabulate(b, [1.0, 1.0, 0.5]); assert r[-1] == {1: 1.0, 2: 1.5}

def test_overvote_exhausts():
    r = tabulate([[1], [1], [2], [2], [3, 'OV', 2]], [1] * 5); assert r[-1] == {1: 2, 2: 2}

def test_two_skips_exhaust_one_skip_does_not():
    r = tabulate([[1]] * 3 + [[2]] * 3 + [[3, None, 2], [3, None, None, 1]], [1] * 8)
    assert r[-1] == {1: 3, 2: 4}
