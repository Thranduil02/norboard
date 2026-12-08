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


# ---------------------------------------------------------------------------------------------------------------
# Fixed-maps model family (decision of 8 December 2026: existing districts and offices are kept; land can only change
# how much each local unit's votes count inside a contest).
#
# Every weighted model is linear-fractional in alpha:  margin(alpha) = 100 (X + alpha Y) / (Z + alpha W)
#   M2  Norwegian      w_i = P_i + alpha A_i,           unit contributes its margin share d_i = (a_i - b_i)/V_i
#   M2U county-unit    w_i = P_i + alpha A_i,           unit contributes sign(a_i - b_i)   (winner-take-all per unit)
#   M3  ballot         w_i = V_i (1 + alpha A_i/P_i),   unit contributes d_i
#   M1  population     = M2 at alpha = 0;   M4 land only = M2 as alpha -> infinity (Y/W)
# The sign changes at alpha* = -X/Y; only finite positive alpha* is reported (inf = no crossing).
# ---------------------------------------------------------------------------------------------------------------
MODELS = ('M2', 'M2U', 'M3')

def lf_coefficients(a, b, V, P, A, model):
    a, b, V, P, A = map(_as, (a, b, V, P, A))
    with np.errstate(divide='ignore', invalid='ignore'):
        d = (a - b) / V
        q = A / P
    ok = np.isfinite(d) & np.isfinite(P) & np.isfinite(A)
    if model == 'M2':
        c, base, slope = d, P, A
    elif model == 'M2U':
        c, base, slope = np.sign(a - b), P, A
    elif model == 'M3':
        ok &= np.isfinite(q)
        c, base, slope = d, V, V * q
    else:
        raise ValueError(model)
    c, base, slope = c[ok], base[ok], slope[ok]
    return float(np.sum(base * c)), float(np.sum(slope * c)), float(np.sum(base)), float(np.sum(slope))

def lf_margin(coef, alpha):
    X, Y, Z, W = coef
    if np.isinf(alpha):
        return 100.0 * Y / W if W else float('nan')
    den = Z + alpha * W
    return 100.0 * (X + alpha * Y) / den if den else float('nan')

def lf_critical_alpha(coef):
    X, Y, Z, W = coef
    if Y == 0:
        return float('inf')
    x = -X / Y
    return float(x) if x > 0 else float('inf')

def land_share(P_total, A_total, alpha):
    """lambda = alpha A / (P + alpha A): share of total weight carried by land."""
    return alpha * A_total / (P_total + alpha * A_total)

def alpha_for_land_share(lam, P_total, A_total):
    return lam / (1.0 - lam) * P_total / A_total

# Norway's 2024 allocation (effective 2025 election): sums of the 19 constituencies, KDD table of 23 May 2024.
NORWAY_2024_P = 5_550_203
NORWAY_2024_A = 323_808  # km^2, land incl. fresh water (Kartverket definition)
NORWAY_LAMBDA = land_share(NORWAY_2024_P, NORWAY_2024_A, 1.8)
