import math, numpy as np, pytest, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
from norboard import models as M

rng = np.random.default_rng(0)
def units(n=30):
    V = rng.integers(100, 10000, n).astype(float)
    a = np.floor(V * rng.uniform(0.2, 0.7, n)); b = np.floor((V - a) * rng.uniform(0.5, 1.0, n))
    P = rng.uniform(1e3, 1e6, n); A = rng.uniform(1, 5e3, n)
    return a, b, V, P, A

def test_alpha_zero_is_population_weighting():
    a, b, V, P, A = units()
    d = (a - b) / V
    assert M.norwegian_margin(a, b, V, P, A, 0) == pytest.approx(100 * np.sum(P * d) / P.sum(), rel=1e-12)

def test_ballot_alpha_zero_is_actual():
    a, b, V, P, A = units()
    assert M.ballot_margin(a, b, V, P, A, 0) == pytest.approx(M.actual_margin(a, b, V), rel=1e-12)

def test_land_limit():
    a, b, V, P, A = units(); d = (a - b) / V
    assert M.norwegian_margin(a, b, V, P, A, 1e12) == pytest.approx(100 * np.sum(A * d) / A.sum(), rel=1e-6)

def test_single_unit_invariance():
    for alpha in (0, 1.8, 50):
        assert M.norwegian_margin([60], [30], [100], [5e4], [300], alpha) == pytest.approx(30.0)
        assert M.ballot_margin([60], [30], [100], [5e4], [300], alpha) == pytest.approx(30.0)

def test_uniform_shares_invariant():
    V = np.array([100., 200, 300]); a = 0.55 * V; b = 0.40 * V
    assert M.norwegian_margin(a, b, V, [1, 2, 3], [9, 8, 7]) == pytest.approx(15.0)

def test_closed_form_derivative_and_crossing():
    a, b, V, P, A = units(); d = (a - b) / V
    Pt, At = P.sum(), A.sum(); SP, SA = np.sum(P*d)/Pt, np.sum(A*d)/At
    for alpha in (0.3, 1.8, 7.0):
        S = M.norwegian_margin(a, b, V, P, A, alpha) / 100
        assert S == pytest.approx((Pt*SP + alpha*At*SA) / (Pt + alpha*At), rel=1e-12)
        h = 1e-6
        num = (M.norwegian_margin(a, b, V, P, A, alpha+h) - M.norwegian_margin(a, b, V, P, A, alpha-h)) / (200*h)
        assert num == pytest.approx(Pt*At*(SA-SP)/(Pt+alpha*At)**2, rel=1e-5)

def test_exact_critical_crossing():
    # urban unit favours a, rural unit favours b
    a = np.array([700., 30]); b = np.array([300., 70]); V = np.array([1000., 100]); P = np.array([1e5, 1e3]); A = np.array([10., 1e4])
    x = M.critical_alpha(a, b, V, P, A)
    assert 0 < x < math.inf
    assert M.norwegian_margin(a, b, V, P, A, x) == pytest.approx(0, abs=1e-9)
    assert M.norwegian_margin(a, b, V, P, A, 0.99*x) > 0 > M.norwegian_margin(a, b, V, P, A, 1.01*x)

def test_no_crossing_when_same_sign():
    assert M.critical_alpha([60, 70], [40, 30], [100, 100], [10, 10], [1, 100]) == math.inf

def test_zero_denominator_units_excluded():
    m1 = M.norwegian_margin([60, 0], [40, 0], [100, 0], [10, 99], [1, 99])
    assert m1 == pytest.approx(20.0)

def test_exact_tie():
    assert M.norwegian_margin([50, 50], [50, 50], [100, 100], [1, 2], [3, 4]) == 0.0

def test_weight_conservation():
    a, b, V, P, A = units()
    w = M.norwegian_weights(P, A, 1.8)
    assert w.sum() == pytest.approx(P.sum() + 1.8 * A.sum(), rel=1e-12)
