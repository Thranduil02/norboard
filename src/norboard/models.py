"""Pure weighting functions. All margins are signed percentage points, leader minus runner-up.

For units i with population P_i, land area A_i (km^2), valid ballots V_i and candidate votes a_i, b_i:
  M0 actual      : sum(a-b)/sum(V)
  M2 Norwegian   : sum w_i (a_i-b_i)/V_i / sum w_i,  w_i = P_i + alpha*A_i
  M3 ballot      : sum w_i (a_i-b_i)/V_i / sum w_i,  w_i = V_i * (1 + alpha*A_i/P_i)
Units with missing P, A or vote data are excluded from both numerator and denominator (legacy V10 behaviour);
callers must report how many units were excluded.
"""
from __future__ import annotations
import numpy as np

def _as(x):
    return np.asarray(x, dtype=float)

def weighted_margin(a, b, V, w) -> float:
    a, b, V, w = map(_as, (a, b, V, w))
    with np.errstate(divide='ignore', invalid='ignore'):
        d = (a - b) / V
    ok = np.isfinite(d) & np.isfinite(w)
    if not ok.any() or w[ok].sum() == 0:
        return float('nan')
    return float(100.0 * np.sum(w[ok] * d[ok]) / np.sum(w[ok]))

def norwegian_weights(P, A, alpha=1.8):
    return _as(P) + alpha * _as(A)

def ballot_weights(V, P, A, alpha=1.8):
    P = _as(P)
    with np.errstate(divide='ignore', invalid='ignore'):
        return _as(V) * (1.0 + alpha * _as(A) / P)

def norwegian_margin(a, b, V, P, A, alpha=1.8):
    return weighted_margin(a, b, V, norwegian_weights(P, A, alpha))

def ballot_margin(a, b, V, P, A, alpha=1.8):
    return weighted_margin(a, b, V, ballot_weights(V, P, A, alpha))

def actual_margin(a, b, V):
    a, b, V = map(_as, (a, b, V))
    return float(100.0 * (a.sum() - b.sum()) / V.sum())

def critical_alpha(a, b, V, P, A):
    """Positive alpha* at which the Norwegian-model margin between a and b changes sign (two-candidate case).
    S(alpha) = (P*D_P + alpha*A*D_A)/(P + alpha*A); zero at alpha* = -P*D_P/(A*D_A). Returns inf if none."""
    a, b, V, P, A = map(_as, (a, b, V, P, A))
    d = (a - b) / V
    Pt, At = P.sum(), A.sum()
    DP, DA = np.sum(P * d) / Pt, np.sum(A * d) / At
    if DA == 0 or At == 0:
        return float('inf')
    x = -Pt * DP / (At * DA)
    return float(x) if x > 0 else float('inf')
