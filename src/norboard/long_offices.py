"""Long series for President, Senate and Governor (1900-2020) from Algara & Amlani county returns.

Each contest is checked before use:
- county set: the counties with returns, with population and in the 2020 land basis must coincide (long_series.margins);
- uncontested: the smaller major party has under 5% of the two-party vote statewide, or no candidate;
- third-party winner: votes for others exceed both major parties statewide (only for seat counts);
- completeness: a county whose share of the state's two-party vote is under half (or over twice) its share in the
  nearest presidential contest of the same state is suspect; the contest is excluded when suspect counties hold over
  1% of the state's population. The presidential reference is itself checked against the state's official result.
Margins are two-party, (R - D)/(R + D), in percentage points.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import long_series as LS

ALPHA = 3.92
UNCONTESTED = 0.05
SUSPECT_LOW, SUSPECT_HIGH, SUSPECT_POP = 0.5, 2.0, 0.01
MIN_REF_SHARE = 0.001


class Population:
    """Resident population of a county in any year 1900-2024: decennial interpolation to 1990, then the July-1
    estimates (even years) with geometric interpolation for odd years."""

    def __init__(self, cen, recent):
        self.cen = cen
        self.recent = recent
        self._cache = {}

    def __call__(self, year):
        if year in self._cache:
            return self._cache[year]
        if year <= 1990:
            res = LS.interpolate(self.cen, year)
        else:
            def even(y):
                q = self.recent[self.recent.year == y]
                return pd.Series(q.P.values, index=q.fips).rename(index=lambda f: LS.RECODE.get(f, f)) \
                    .groupby(level=0).sum()
            if year % 2 == 0:
                s = even(year)
            else:
                a, b = even(year - 1), even(year + 1)
                idx = a.index.intersection(b.index)
                s = np.sqrt(a[idx] * b[idx])
            res = (s, set())
        self._cache[year] = res
        return res


def county_shares(g):
    t = g.assign(fips=g.fips.map(lambda f: LS.RECODE.get(f, f))).groupby('fips')[['R', 'D']].sum().sum(axis=1)
    return t / t.sum()


def contest(g, P, new, A, state, ref_shares):
    """g: county rows (fips, R, D, T) of one contest. Returns a result dict (with 'excluded' when not usable)."""
    R, D, T = g.R.sum(), g.D.sum(), g['T'].sum()
    out = {'D_votes': float(D), 'R_votes': float(R), 'T_votes': float(T)}
    if R + D <= 0 or min(R, D) / (R + D) < UNCONTESTED:
        return {**out, 'excluded': 'uncontested'}
    out['third_party_lead'] = bool((T - R - D) > max(R, D) and (T - R - D) > 0.4 * T)
    if ref_shares is not None:
        sh = county_shares(g)
        ref = ref_shares.reindex(sh.index)
        ok = ref > MIN_REF_SHARE
        bad = sh[ok & ((sh < SUSPECT_LOW * ref) | (sh > SUSPECT_HIGH * ref))].index
        miss = ref_shares.index.difference(sh.index)
        miss = miss[ref_shares[miss] > MIN_REF_SHARE]
        sus = list(bad) + list(miss)
        if sus:
            Ps = P[P.index.str[:2] == state]
            frac = Ps.reindex(sus).fillna(0).sum() / Ps.sum()
            out['suspect_counties'] = '|'.join(sus)
            if frac > SUSPECT_POP:
                return {**out, 'excluded': f'incomplete county returns ({frac:.1%} of population)'}
    res = LS.margins(g[['fips', 'R', 'D', 'T']], P, A, state, new)
    if 'excluded' in res:
        return {**out, **{k: (v if isinstance(v, str) else '|'.join(map(str, v))) for k, v in res.items()}}
    lam = ALPHA * res['A'] / (res['P'] + ALPHA * res['A'])
    SP, SA = res['S_P'], res['S_A']
    crit = (res['P'] / res['A']) * (-SP / SA) if np.sign(SP) != np.sign(SA) else np.inf
    return {**out, **res, 'lam': lam, 'G': SA - SP, 'L': lam * (SA - SP), 'M2': (1 - lam) * SP + lam * SA,
            'crit_alpha': crit}
