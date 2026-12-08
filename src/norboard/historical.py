"""Historical county inputs (1990-2024) for the fixed-maps models: population by election year, a fixed land-area
basis, and county harmonisation.

Population: July 1 resident population of the election year from Census intercensal series (1990s: stch-icen;
2000s: co-est00int-tot; 2010s: cc-est2020int-agesex YEAR codes 2-11), and Vintage 2025 for 2020-2024. From 2020 the
Vintage 2025 file uses Connecticut's planning regions; old-county figures are apportioned by each region's 2020 block
population in each old county (flagged as an estimate).

Land area: 2020 Census block ALAND20 summed to 2020 county equivalents (Connecticut's eight old counties in the 2020
block geography) -- one fixed basis for every year, so weights change only through population and boundaries.

Harmonisation: county-equivalents that were created or abolished during 1990-2024 are merged with their neighbours
in any year in which one member is missing from the returns, the population or the area (clusters below).
"""
from __future__ import annotations
import glob, os, re
import numpy as np, pandas as pd

RECODE = {'46113': '46102',   # Shannon -> Oglala Lakota County, SD (renamed 2015)
          '12025': '12086'}   # Dade -> Miami-Dade County, FL (1997)
CLUSTERS = [
    ('08_BROOMFIELD', {'08001', '08013', '08014', '08059', '08123'}),  # Broomfield County created 2001
    ('51_ALLEGHANY', {'51005', '51560'}),                              # Clifton Forge city -> Alleghany 2001
    ('51_HALIFAX', {'51083', '51780'}),                                # South Boston city -> Halifax 1995
    ('51_BEDFORD', {'51019', '51515'}),                                # Bedford city -> Bedford County 2013
    ('30_YELLOWSTONE', {'30031', '30067', '30113'}),                   # Yellowstone NP -> Gallatin/Park 1997
]

def _fips(state, county):
    return state.astype(str).str.zfill(2) + county.astype(str).str.zfill(3)

def population(popest_dir: str, v2025_csv: str, blocks_gz: str, ct_crosswalk: str, years) -> pd.DataFrame:
    rows = []
    for y in years:
        if 1990 <= y <= 1999:
            t = pd.read_csv(os.path.join(popest_dir, f'stch-icen{y}.txt'), sep=r'\s+', header=None, dtype=str,
                            names=['yr', 'fips', 'age', 'racesex', 'hisp', 'pop'])
            t['pop'] = t['pop'].astype(float)
            g = t.groupby('fips')['pop'].sum()
        elif 2000 <= y <= 2009:
            t = pd.read_csv(os.path.join(popest_dir, 'co-est00int-tot.csv'), dtype=str, encoding='latin-1')
            t = t[t.SUMLEV.astype(int) == 50]
            g = pd.Series(t[f'POPESTIMATE{y}'].astype(float).values, index=_fips(t.STATE, t.COUNTY))
        elif 2010 <= y <= 2019:
            fs = sorted(glob.glob(os.path.join(popest_dir, 'cc-est2020int-agesex-*.csv')))
            t = pd.concat(pd.read_csv(f, dtype=str, encoding='latin-1') for f in fs)
            # Census rejected the Maine agesex download; the alldata file (AGEGRP 0 = all ages) carries the same totals
            for f in sorted(glob.glob(os.path.join(popest_dir, 'cc-est2020int-alldata-*.csv'))):
                u = pd.read_csv(f, dtype=str, encoding='latin-1')
                u = u[u.AGEGRP == '0'].rename(columns={'TOT_POP': 'POPESTIMATE'})
                if not t.STATE.isin(u.STATE.unique()).any():
                    t = pd.concat([t, u[['SUMLEV', 'STATE', 'COUNTY', 'YEAR', 'POPESTIMATE']]])
            t = t[t.YEAR.astype(int) == y - 2008]
            g = pd.Series(t.POPESTIMATE.astype(float).values, index=_fips(t.STATE, t.COUNTY))
        elif 2020 <= y <= 2025:
            t = pd.read_csv(v2025_csv, dtype=str, encoding='latin-1')
            t = t[t.SUMLEV == '050']
            g = pd.Series(t[f'POPESTIMATE{y}'].astype(float).values, index=t.STATE + t.COUNTY)
            g = _ct_old_counties(g, blocks_gz, ct_crosswalk)
        else:
            raise ValueError(y)
        g = g.rename(index=lambda f: RECODE.get(f, f)).groupby(level=0).sum()
        rows.append(pd.DataFrame({'year': y, 'fips': g.index, 'P': g.values}))
    return pd.concat(rows, ignore_index=True)

_CT_SHARES = None
def _ct_old_counties(g: pd.Series, blocks_gz: str, ct_crosswalk: str) -> pd.Series:
    """Replace CT planning regions (091xx) by the eight old counties using 2020 block population shares."""
    global _CT_SHARES
    if _CT_SHARES is None:
        b = pd.read_csv(blocks_gz, dtype={'GEOID20': str})
        b = b[b.GEOID20.str[:2] == '09']
        cw = pd.read_csv(ct_crosswalk, dtype=str, encoding='utf-8-sig')
        b['region'] = b.GEOID20.map(dict(zip(cw.block_fips_2020, cw.ce_fips_2022)))
        b['old'] = b.GEOID20.str[:5]
        m = b.dropna(subset=['region']).groupby(['region', 'old']).POP20.sum()
        _CT_SHARES = (m / m.groupby(level=0).transform('sum')).rename('share').reset_index()
    regions = g[g.index.str.startswith('091')]
    if regions.empty:
        return g
    s = _CT_SHARES.assign(P=lambda d: d.region.map(regions) * d.share).groupby('old').P.sum()
    return pd.concat([g[~g.index.str.startswith('09')], s])

def land_area_2020(blocks_gz: str) -> pd.Series:
    b = pd.read_csv(blocks_gz, dtype={'GEOID20': str}, usecols=['GEOID20', 'ALAND20'])
    a = b.groupby(b.GEOID20.str[:5]).ALAND20.sum() / 1e6
    return a.rename(index=lambda f: RECODE.get(f, f)).groupby(level=0).sum()

def harmonise(fips_returns: set, fips_pop: set, fips_area: set):
    """Map county codes to analysis units for one election year: a cluster is merged whenever its members present in
    the returns, the population and the area are not the same set. Returns (mapping, clusters_used)."""
    mapping, used = {}, []
    for name, members in CLUSTERS:
        r, p, a = members & fips_returns, members & fips_pop, members & fips_area
        if not (r | p | a):
            continue
        if not (r == p == a):
            for m in members:
                mapping[m] = name
            used.append(name)
    return mapping, used

def build_units(returns: pd.DataFrame, P: pd.Series, A: pd.Series):
    """returns: rows fips, candidate, votes for one contest. Returns unit-level wide table and diagnostics."""
    r = returns.copy()
    r['fips'] = r.fips.map(lambda f: RECODE.get(f, f))
    states = set(r.fips.str[:2])                      # harmonise within the contest's own state(s) only
    P = P[P.index.str[:2].isin(states)]
    A = A[A.index.str[:2].isin(states)]
    mapping, used = harmonise(set(r.fips), set(P.index), set(A.index))
    r['unit'] = r.fips.map(lambda f: mapping.get(f, f))
    Pu = P.groupby(lambda f: mapping.get(f, f)).sum()
    Au = A.groupby(lambda f: mapping.get(f, f)).sum()
    wide = r.pivot_table(index='unit', columns='candidate', values='votes', aggfunc='sum', fill_value=0)
    diag = {'clusters': used,
            'units_missing_population': sorted(set(wide.index) - set(Pu.index)),
            'units_missing_area': sorted(set(wide.index) - set(Au.index))}
    return wide, Pu.reindex(wide.index), Au.reindex(wide.index), diag

def incomplete_units(V, ref, threshold=0.5):
    """Units whose value (e.g. share of the state's votes) is below `threshold` x a reference value (e.g. the
    county's typical share in neighbouring contests); units without a reference are not judged."""
    V, ref = np.asarray(V, float), np.asarray(ref, float)
    with np.errstate(invalid='ignore'):
        return np.isfinite(ref) & (ref > 0) & (V < threshold * ref)
