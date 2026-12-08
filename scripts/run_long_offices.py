"""Senate (1914-2020) and Governor (1900-2020) long series, 48 contiguous states.

Usage: python -I scripts/run_long_offices.py HIST_DIR LONG_DIR
HIST_DIR: population.parquet (run_historical.py). LONG_DIR: long_state_year.csv (run_long_series.py), whose
presidential state-years passed the check against the official state result and serve as references here.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyreadr

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from norboard import historical as H, long_series as LS, long_offices as LO  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
EXT, RAW = ROOT / 'data/external', ROOT / 'data/raw'
SKIP = {'AK', 'HI', 'DC'}
FILES = {'senate': ('dataverse_shareable_us_senate_county_returns_1908_2020.Rdata', 'senate_elections_release'),
         'governor': ('dataverse_shareable_gubernatorial_county_returns_1865_2020.Rdata', 'gov_elections_release'),
         'president': ('dataverse_shareable_presidential_county_returns_1868_2020.Rdata', 'pres_elections_release')}


def load(office):
    f, k = FILES[office]
    d = pyreadr.read_r(str(EXT / 'algara_amlani' / f))[k]
    d = d.rename(columns={'republican_raw_votes': 'R', 'democratic_raw_votes': 'D', 'raw_county_vote_totals': 'T'})
    d['year'] = d.election_year.astype(int)
    d[['R', 'D', 'T']] = d[['R', 'D', 'T']].astype(float).fillna(0.0)
    d['T'] = np.maximum(d['T'], d.R + d.D)
    if 'election_id' not in d:
        d['election_id'] = d.year.astype(str) + ' ' + d.state
    return d[(d.year >= 1900) & ~d.state.isin(SKIP)]


def reference(pres, valid):
    """County shares of the two-party presidential vote for validated state-years."""
    ref = {}
    for (y, st), g in pres.groupby(['year', 'state']):
        if (y, st) in valid:
            ref[(y, st)] = LO.county_shares(g)
    return ref


def nearest_ref(ref, y, st):
    c = [(abs(y - yy), yy) for (yy, s) in ref if s == st and abs(y - yy) <= 4]
    if not c:
        return None
    dmin = min(c)[0]
    use = [ref[(yy, st)] for d, yy in c if d == dmin]
    return pd.concat(use, axis=1).mean(axis=1) if len(use) > 1 else use[0]


def main(hist, longdir):
    longdir = Path(longdir)
    cen = LS.read_cencounts(str(EXT / 'census_cencounts'))
    pop = LO.Population(cen, pd.read_parquet(Path(hist) / 'population.parquet'))
    A = H.land_area_2020(str(RAW / 'census_blocks_national.csv.gz'))
    pres_ok = pd.read_csv(longdir / 'long_state_year.csv')
    ref = reference(load('president'), set(zip(pres_ok.year, pres_ok.state)))
    rows = []
    for office in ('senate', 'governor'):
        d = load(office)
        for eid, g in d.groupby('election_id'):
            y, st = int(g.year.iloc[0]), g.state.iloc[0]
            P, new = pop(y)
            r = LO.contest(g[['fips', 'R', 'D', 'T']], P, new, A, str(g.sfips.iloc[0]).zfill(2),
                           nearest_ref(ref, y, st))
            rows.append({'office': office, 'election_id': eid, 'year': y, 'state': st,
                         'special': str(g.election_type.iloc[0]) == 'S',
                         'seat_class': g.get('seat_class', pd.Series([''])).iloc[0], 'dem': g.dem_nominee.iloc[0],
                         'rep': g.rep_nominee.iloc[0], **r})
    out = pd.DataFrame(rows)
    out['flip_default'] = out.G.notna() & (np.sign(out.S_P) != np.sign(out.M2))
    out.to_csv(longdir / 'long_offices_contests.csv', index=False, float_format='%.6g')
    ok = out[out.G.notna()]
    print(out.groupby('office').size().to_dict(), ok.groupby('office').size().to_dict())
    print(out[out.G.isna()].groupby(['office', out.excluded.str.split(' \\(').str[0]]).size().to_string())


if __name__ == '__main__':
    main(*sys.argv[1:3])
