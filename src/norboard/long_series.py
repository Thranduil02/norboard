"""Long presidential series (1900-2020) for the land-gap decomposition.

Returns: Algara & Amlani (2021), county Democratic, Republican and total presidential votes, 1868-2020 (CC0).
Margins are two-party (R - D)/(R + D): the source's all-candidate totals are unreliable in places (St. Louis County,
MO, is doubled in every year checked). Each state-year is checked against the same authors' state-level results.
Population: Census decennial county counts 1900-1990 (Forstall 1995/96, archived census.gov `cencounts` files),
interpolated geometrically to the election year from the bracketing censuses (an estimate; censuses are on 1 April);
from 1992 the July-1 Census estimates used in `historical`.
Land: 2020 block land area, fixed.

Boundaries: the fixed 2020 area is valid only where a state's county set in the election year is the 2020 set. A
state-year is therefore used only when the counties with returns, the counties with population and the 2020 county
set coincide after the known recodes and clusters; otherwise it is excluded and the unmatched codes are recorded.
Territory transfers between counties that both exist are not detected (stated as a limitation).
"""
from __future__ import annotations
import glob, os, re
import numpy as np, pandas as pd
from .historical import RECODE as _RECODE, CLUSTERS

RECODE = {**_RECODE,
          '32025': '32510',   # Ormsby County -> Carson City, NV (consolidated 1969; same territory)
          '46131': '46071'}   # Washabaugh County -> Jackson County, SD (merged 1983; census counted it with Jackson)
# Parent and child counties created after 1920 (merged whenever the child is missing from any of the three sets)
LONG_CLUSTERS = [
    ('04_YUMA', {'04027', '04012'}),                       # La Paz from Yuma, 1983
    ('35_VALENCIA', {'35061', '35006'}),                   # Cibola from Valencia, 1981
    ('35_LOS_ALAMOS', {'35028', '35043', '35049'}),        # Los Alamos from Sandoval and Santa Fe, 1949
    ('55_MENOMINEE', {'55078', '55115', '55083'}),         # Menominee from Shawano and Oconto, 1961
]
TINY = 0.005                  # population-only units below this share of the state are dropped (e.g. national parks)
NEW_MAX = 0.01                # new counties estimated from the later census: at most this share of the state

_LINE = re.compile(r'^(\d{5})\s+(.*)$')


def read_cencounts(directory: str) -> pd.DataFrame:
    """Parse the 49 per-state files: blocks headed 'FIPS 1990 1980 ...'. '---' = county not yet in existence."""
    rows = []
    for f in sorted(glob.glob(os.path.join(directory, '??190090.txt'))):
        years = None
        for raw in open(f, encoding='latin-1'):
            line = raw.rstrip('\r\n')
            h = [t for t in line.split() if t != 'FIPS']
            if h and all(re.fullmatch(r'19[0-9]0', t) for t in h):   # header; Alabama's omits 'FIPS'
                years = [int(x) for x in h]
                continue
            m = _LINE.match(line.strip())
            if not m or years is None:
                continue
            toks = m.group(2).split()
            vals = toks[:len(years)]
            for y, v in zip(years, vals):
                rows.append((m.group(1), y, np.nan if v.startswith('-') else float(v.replace(',', ''))))
    d = pd.DataFrame(rows, columns=['fips', 'year', 'P'])
    d = d[(d.fips.str[2:] != '000')].drop_duplicates(['fips', 'year'])
    return d


def interpolate(cen: pd.DataFrame, year: int):
    """Geometric interpolation between the censuses bracketing `year` (1900 <= year <= 1990). A county created
    between the two censuses takes the later census figure; it is returned in `new` because its parent's figure
    then also contains it (double count, bounded by NEW_MAX in `margins`)."""
    y0 = 10 * (year // 10)
    y1 = y0 + 10 if year % 10 else y0
    w = cen.pivot(index='fips', columns='year', values='P')
    if y0 == y1:
        s = w[y0]
    else:
        a, b, t = w[y0], w[y1], (year - y0) / 10
        s = np.where((a > 0) & (b > 0), a * (b / a) ** t, np.nan)
        s = pd.Series(s, index=w.index)
        s[(a > 0) & b.isna()] = np.nan          # county abolished before the next census: not used
        new = a.isna() & (b > 0)
        s[new] = b[new]
    s = s.dropna()
    s = s[s > 0]
    new = set(s.index[s.index.isin(w.index[new])]) if y0 != y1 else set()
    s = s.rename(index=lambda f: RECODE.get(f, f)).groupby(level=0).sum()
    return s, {RECODE.get(f, f) for f in new}


def margins(returns: pd.DataFrame, P: pd.Series, A: pd.Series, state: str, new=frozenset()):
    """One state-year. returns: fips, R, D, T. Returns a dict of margins (R minus D, points) or the reason for
    exclusion."""
    r = returns.copy()
    r['fips'] = r.fips.map(lambda f: RECODE.get(f, f))
    r = r[r['T'] > 0]
    P = P[P.index.str[:2] == state]
    A = A[A.index.str[:2] == state]
    fr, fp, fa = set(r.fips), set(P.index), set(A.index)
    mapping = {}
    for name, members in CLUSTERS + LONG_CLUSTERS:
        if members & (fr | fp | fa) and not (members & fr == members & fp == members & fa):
            mapping.update({m: name for m in members})
    key = lambda f: mapping.get(f, f)
    r['u'] = r.fips.map(key)
    R = r.groupby('u')[['R', 'D', 'T']].sum()
    Pu, Au = P.groupby(key).sum(), A.groupby(key).sum()
    flags = []
    tiny = [u for u in Pu.index if u not in R.index and u not in Au.index and Pu[u] < TINY * Pu.sum()]
    if tiny:
        flags.append('dropped_population_only:' + '|'.join(tiny))
        Pu = Pu.drop(tiny)
    nw = sorted(u for u in Pu.index if u in new and u in R.index)
    if nw:
        share = Pu[nw].sum() / Pu.sum()
        if share > NEW_MAX:
            return {'excluded': f'counties created between censuses hold {share:.1%} of the population', 'new': nw}
        flags.append('new_county_later_census:' + '|'.join(nw))
    ur, up, ua = set(R.index), set(Pu.index), set(Au.index)
    if not (ur == up == ua):
        return {'excluded': 'county set differs from 2020',
                'no_returns': sorted((up | ua) - ur), 'no_pop': sorted((ur | ua) - up),
                'not_2020': sorted((ur | up) - ua)}
    R = R[(R.R + R.D) > 0]
    m = 100 * (R.R - R.D) / (R.R + R.D)               # two-party margin: some source totals are unreliable
    Pu, Au = Pu[m.index], Au[m.index]
    return {'units': len(m), 'flags': ';'.join(flags), 'actual': 100 * (R.R.sum() - R.D.sum()) / (R.R.sum() + R.D.sum()),
            'S_P': float((Pu * m).sum() / Pu.sum()), 'S_A': float((Au * m).sum() / Au.sum()),
            'P': float(Pu.sum()), 'A': float(Au.sum()), 'V': float(R['T'].sum()),
            'D_two_party': float(R.D.sum() / (R.R.sum() + R.D.sum()))}
