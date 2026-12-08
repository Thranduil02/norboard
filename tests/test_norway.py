import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
from norboard import norway, models

def test_reproduces_official_2025_allocation():
    P = {k: v[0] for k, v in norway.ALLOCATION_2025.items()}
    A = {k: v[1] for k, v in norway.ALLOCATION_2025.items()}
    s = norway.apportion(P, A)
    assert s == {k: v[2] for k, v in norway.ALLOCATION_2025.items()}
    assert min(s.values()) >= 4

def test_area_factor_moves_nine_seats():
    P = {k: v[0] for k, v in norway.ALLOCATION_2025.items()}
    A = {k: v[1] for k, v in norway.ALLOCATION_2025.items()}
    s, s0 = norway.apportion(P, A), norway.apportion(P, A, alpha=0)
    assert sum(max(0, s[k] - s0[k]) for k in s) == 9

def test_totals_match_models_constants():
    assert sum(v[0] for v in norway.ALLOCATION_2025.values()) == models.NORWAY_2024_P
    assert sum(v[1] for v in norway.ALLOCATION_2025.values()) == models.NORWAY_2024_A
