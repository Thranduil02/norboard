"""Combine President, Senate and Governor series (1900-2026) and House 2026; trends, breaks, flips.

Usage: python -I scripts/analyse_all_offices.py WORK_DIR
Inputs: long/long_state_year.csv, long/long_offices_contests.csv, trend/trend_contests.csv,
out_models/models_2026.csv. Outputs in WORK_DIR/all/.
Margins: two-party for 1900-2020 (Algara & Amlani), all-candidate for 2022-2026; both R minus D, points.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ALPHA = 3.92


def contests(work):
    p = pd.read_csv(work / 'long/long_state_year.csv')
    p = p.assign(office='president', special=False, source='Algara-Amlani')[
        ['office', 'year', 'state', 'special', 'S_P', 'S_A', 'actual', 'lam', 'G', 'L', 'M2', 'crit_alpha', 'P', 'A',
         'source']]
    o = pd.read_csv(work / 'long/long_offices_contests.csv')
    o = o[o.G.notna()].assign(source='Algara-Amlani')
    o = o[~o.third_party_lead.fillna(False).astype(bool)]
    o = o[(o.office != 'senate') | (o.year >= 1914)]          # popular election of senators from 1914
    o = o[['office', 'year', 'state', 'special', 'S_P', 'S_A', 'actual', 'lam', 'G', 'L', 'M2', 'crit_alpha', 'P',
           'A', 'source']]
    t = pd.read_csv(work / 'trend/trend_contests.csv')
    t = t[(t.office == 'president') & (t.year == 2024) | (t.office == 'senate') & t.year.isin([2022, 2024])]
    t = t.rename(columns={'rd_M1': 'S_P', 'rd_M4': 'S_A', 'rd_actual': 'actual', 'rd_M2': 'M2', 'crit_M2': 'crit_alpha'})
    t = t.assign(special=False, source='Heideman', P=np.nan, A=np.nan)[o.columns]
    m = pd.read_csv(work / 'out_models/models_2026.csv')
    m = m[(m.outcome == 'won') & m.actual_party.isin(['D', 'R']) & m.other_party.isin(['D', 'R'])
          & (m.actual_party != m.other_party) & (m.state != 'AK')].copy()
    sgn = np.where(m.actual_party == 'R', 1.0, -1.0)
    m = pd.DataFrame({'office': m.office.str.lower(), 'year': 2026, 'state': m.state, 'special': False,
                      'S_P': sgn * m.M1, 'S_A': sgn * m.M4, 'actual': sgn * m.actual, 'lam': m.lambda_race,
                      'G': sgn * (m.M4 - m.M1), 'L': sgn * (m.M2 - m.M1), 'M2': sgn * m.M2, 'crit_alpha': m.crit_M2,
                      'P': np.nan, 'A': np.nan, 'source': 'CallTheMap'})
    d = pd.concat([p, o, t, m], ignore_index=True)
    d['flip'] = np.sign(d.S_P) != np.sign(d.M2)
    d['flip_to'] = np.where(d.flip, np.where(d.M2 > 0, 'R', 'D'), '')
    return d


def yearly(d):
    g = d.groupby(['office', 'year'])
    return g.agg(n=('state', 'size'), G=('G', 'mean'), G_med=('G', 'median'), L=('L', 'mean'), lam=('lam', 'mean'),
                 share_G_pos=('G', lambda x: (x > 0).mean()), flips_to_R=('flip_to', lambda x: (x == 'R').sum()),
                 flips_to_D=('flip_to', lambda x: (x == 'D').sum())).reset_index()


def fe_slope(x):
    x = x.copy()
    x['t'] = (x.year - 2000) / 10
    x['tc'] = x.t - x.groupby('state').t.transform('mean')
    x['Gc'] = x.G - x.groupby('state').G.transform('mean')
    b = (x.tc * x.Gc).sum() / (x.tc ** 2).sum()
    e = x.Gc - b * x.tc
    k = x.state.nunique()
    se = np.sqrt((x.assign(s=x.tc * e).groupby('state').s.sum() ** 2).sum()) / (x.tc ** 2).sum() * np.sqrt(k / (k - 1))
    return float(b), float(se), int(k), int(len(x))


def piecewise_break(x, lo=1940, hi=2012):
    """Continuous two-segment linear fit of G on year with state fixed effects; break year by least squares."""
    best = None
    for b in range(lo, hi + 1):
        t1 = (x.year - b).clip(upper=0) / 10
        t2 = (x.year - b).clip(lower=0) / 10
        X = pd.DataFrame({'t1': t1, 't2': t2})
        Xc = X - X.groupby(x.state).transform('mean')
        yc = x.G - x.groupby('state').G.transform('mean')
        beta, *_ = np.linalg.lstsq(Xc.values, yc.values, rcond=None)
        sse = float(((yc.values - Xc.values @ beta) ** 2).sum())
        if best is None or sse < best[0]:
            best = (sse, b, beta)
    return best[1], float(best[2][0]), float(best[2][1])


def break_ci(x, reps=200, seed=1):
    rng = np.random.default_rng(seed)
    states = x.state.unique()
    out = []
    for _ in range(reps):
        s = rng.choice(states, len(states), replace=True)
        xb = pd.concat([x[x.state == st].assign(state=f'{st}_{i}') for i, st in enumerate(s)])
        out.append(piecewise_break(xb)[0])
    return [int(np.percentile(out, 5)), int(np.percentile(out, 95))]


def main(work):
    work = Path(work)
    out = work / 'all'
    out.mkdir(exist_ok=True)
    d = contests(work)
    d.to_csv(out / 'all_contests.csv', index=False, float_format='%.6g')
    y = yearly(d)
    y.to_csv(out / 'all_by_year.csv', index=False, float_format='%.6g')
    res = {'counts': d.groupby('office').size().to_dict(),
           'years': {o: [int(g.year.min()), int(g.year.max())] for o, g in d.groupby('office')}}
    res['slopes'], res['breaks'] = {}, {}
    for o in ('president', 'senate', 'governor'):
        x = d[(d.office == o) & (d.year <= 2020) & (d.source == 'Algara-Amlani')]
        x = x[x.year >= (1932 if o == 'president' else 1920)]
        b, s1, s2 = piecewise_break(x)
        res['breaks'][o] = {'break_year': b, 'slope_before_per_decade': s1, 'slope_after_per_decade': s2,
                            'break_90pct_bootstrap': break_ci(x)}
        res['slopes'][o] = {'before_1996': fe_slope(x[x.year <= 1996]), 'from_1996': fe_slope(x[x.year >= 1996])}
    dec = d.assign(decade=(d.year // 10) * 10)
    res['flips_by_decade'] = {o: g.groupby('decade').flip_to.agg(
        to_R=lambda z: int((z == 'R').sum()), to_D=lambda z: int((z == 'D').sum()), n='size').reset_index()
        .to_dict('records') for o, g in dec.groupby('office')}
    res['era_means'] = {o: g.groupby(pd.cut(g.year, [1899, 1930, 1960, 1990, 2010, 2030])).agg(
        G=('G', 'mean'), L=('L', 'mean'), lam=('lam', 'mean'), n=('G', 'size')).reset_index()
        .assign(year=lambda z: z.year.astype(str)).to_dict('records') for o, g in d.groupby('office')}
    (out / 'all_summary.json').write_text(json.dumps(res, indent=1, default=float))
    print(json.dumps({k: res[k] for k in ('counts', 'years', 'slopes', 'breaks')}, indent=1, default=float))


if __name__ == '__main__':
    main(sys.argv[1])
