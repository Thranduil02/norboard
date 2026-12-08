"""Long presidential series 1900-2020: land-population gap G = S_A - S_P and land effect L = lambda G by state.

Usage: python -I scripts/run_long_series.py HIST_DIR OUT_DIR
HIST_DIR holds population.parquet from run_historical.py (July-1 estimates, 1992-2020).
"""
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyreadr

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from norboard import historical as H, long_series as LS  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
EXT, RAW = ROOT / 'data/external', ROOT / 'data/raw'
ALPHA = 3.92
CHECK = 1.0                     # points of two-party Democratic share; the state file is rounded to 0.1
SKIP = {'02', '15', '11'}
# Pledged electors where the source file departs from the record: 1960 unpledged Democratic electors (Alabama 6 of
# 11, Mississippi all 8) are recorded as Democratic in the source. Faithless electors are counted as pledged.
ELECTOR_CORRECTIONS = {(1960, 'AL'): (5, 0, 6), (1960, 'MS'): (0, 0, 8)}       # Alaska, Hawaii, DC: no county land basis comparable with the rest


def electoral_college(d, st):
    """Pledged electors by year: a modelled state whose certified electors all went to one major party moves as a
    block to the model's winner; every other state (not modelled, split, or won by a third party) keeps its certified
    electors, and their number is reported."""
    rows, changes = [], []
    st = st[st.state != 'US'].copy()
    st = st[st.totev > 0].copy()
    st[['dev', 'rev', 'oev']] = st[['dev', 'rev', 'oev']].fillna(0)
    for (y, k), (dv, rv, ov) in ELECTOR_CORRECTIONS.items():
        st.loc[(st.year == y) & (st.state == k), ['dev', 'rev', 'oev']] = (dv, rv, ov)
    for y, s in st[st.year.between(1932, 1988)].groupby('year'):
        s = s.set_index('state')
        assert (s.dev + s.rev + s.oev == s.totev).all(), y
        m = d[d.year == y].set_index('state')
        tot = {'year': int(y)}
        for k in ['certified', 'actual', 'M1', 'M2']:
            tot.update({f'{k}_D': 0.0, f'{k}_R': 0.0, f'{k}_O': 0.0})
        kept = mismatch = 0
        for st_, r in s.iterrows():
            if not r.totev > 0:
                continue
            block = r.oev == 0 and (r.dev == r.totev or r.rev == r.totev)
            for k in ['certified', 'actual', 'M1', 'M2']:
                if k == 'certified' or st_ not in m.index or not block:
                    tot[f'{k}_D'] += r.dev
                    tot[f'{k}_R'] += r.rev
                    tot[f'{k}_O'] += r.oev
                    continue
                v = {'actual': m.at[st_, 'actual'], 'M1': m.at[st_, 'S_P'], 'M2': m.at[st_, 'M2']}[k]
                tot[f'{k}_R' if v > 0 else f'{k}_D'] += r.totev
                if k != 'actual' and (v > 0) != (r.rev == r.totev):
                    changes.append({'year': int(y), 'state': st_, 'model': k, 'electors': int(r.totev),
                                    'to': 'R' if v > 0 else 'D'})
            if st_ not in m.index or not block:
                kept += r.totev
            elif (m.at[st_, 'actual'] > 0) != (r.rev == r.totev):
                mismatch += 1
        tot['electors_kept_certified'] = kept
        tot['states_rebuilt_winner_differs'] = mismatch
        rows.append(tot)
    return pd.DataFrame(rows), pd.DataFrame(changes)


def main(hist, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    r = pyreadr.read_r(str(EXT / 'algara_amlani/dataverse_shareable_presidential_county_returns_1868_2020.Rdata'))
    r = r['pres_elections_release'].rename(columns={'republican_raw_votes': 'R', 'democratic_raw_votes': 'D',
                                                    'raw_county_vote_totals': 'T'})
    r['year'] = r.election_year.astype(int)
    r[['R', 'D', 'T']] = r[['R', 'D', 'T']].fillna(0.0)
    cen = LS.read_cencounts(str(EXT / 'census_cencounts'))
    A = H.land_area_2020(str(RAW / 'census_blocks_national.csv.gz'))
    pop_recent = pd.read_parquet(Path(hist) / 'population.parquet')
    st_res = pd.read_stata(str(EXT / 'algara_amlani/1868_2020_presvote.dta')).set_index(['year', 'state'])
    rows, excl = [], []
    for y in range(1900, 2021, 4):
        if y <= 1990:
            P, new = LS.interpolate(cen, y)
            psrc = 'decennial census, geometric interpolation'
        else:
            q = pop_recent[pop_recent.year == y]
            P, new = pd.Series(q.P.values, index=q.fips).rename(index=lambda f: LS.RECODE.get(f, f)) \
                .groupby(level=0).sum(), set()
            psrc = 'Census July-1 estimates'
        for st, g in r[r.year == y].groupby('sfips'):
            if st in SKIP:
                continue
            res = LS.margins(g[['fips', 'R', 'D', 'T']], P, A, st, new)
            if 'excluded' not in res:
                o = st_res.loc[(y, g.state.iloc[0])]
                off = 100 * o.dvote / (o.dvote + o.rvote)
                if not np.isfinite(off) or abs(100 * res['D_two_party'] - off) > CHECK:
                    res = {'excluded': 'county returns disagree with the state result',
                           'county_D_two_party': 100 * res['D_two_party'], 'state_D_two_party': off}
            if 'excluded' in res:
                excl.append({'year': y, 'state_fips': st, 'state': g.state.iloc[0], **res})
                continue
            rows.append({'year': y, 'state_fips': st, 'state': g.state.iloc[0], 'pop_source': psrc, **res})
    d = pd.DataFrame(rows)
    d['lam'] = ALPHA * d.A / (d.P + ALPHA * d.A)
    d['G'] = d.S_A - d.S_P
    d['L'] = d.lam * d.G
    d['M2'] = d.S_P + d.L
    d['rho'] = d.P / d.A
    opp = np.sign(d.S_P) != np.sign(d.S_A)
    d['crit_alpha'] = np.where(opp, d.rho * (-d.S_P / d.S_A), np.inf)
    d['flip_default'] = np.sign(d.S_P) != np.sign(d.M2)
    d.to_csv(out / 'long_state_year.csv', index=False, float_format='%.6g')
    pd.DataFrame(excl).to_csv(out / 'long_excluded.csv', index=False)

    agg = d.groupby('year').agg(states=('state', 'size'), lam=('lam', 'mean'), G=('G', 'mean'), L=('L', 'mean'),
                                G_med=('G', 'median'), share_G_pos=('G', lambda x: (x > 0).mean()),
                                flips=('flip_default', 'sum'))
    w = d.assign(wG=d.G * d.P).groupby('year')[['wG', 'P']].sum()
    agg['G_popw'] = w.wG / w.P
    # balanced panel: states present in every year from 1932
    yrs = sorted(d.year[d.year >= 1932].unique())
    cnt = d[d.year >= 1932].groupby('state').year.nunique()
    bal = sorted(cnt[cnt == len(yrs)].index)
    b = d[d.state.isin(bal) & (d.year >= 1932)].groupby('year')[['G', 'L', 'lam']].mean().add_suffix('_bal')
    agg = agg.join(b)
    agg.reset_index().to_csv(out / 'long_by_year.csv', index=False, float_format='%.6g')

    # overlap with the Heideman-based series (1992-2020, same population source)
    t = pd.read_csv(Path(out).parent / 'trend' / 'trend_contests.csv')
    t = t[t.office == 'president'][['year', 'state', 'G', 'L']]
    o = d.merge(t, on=['year', 'state'], suffixes=('_alg', '_hei'))
    overlap = {'n': len(o), 'corr_G': float(np.corrcoef(o.G_alg, o.G_hei)[0, 1]),
               'mean_abs_diff_G': float((o.G_alg - o.G_hei).abs().mean()),
               'max_abs_diff_G': float((o.G_alg - o.G_hei).abs().max()),
               'mean_abs_diff_L': float((o.L_alg - o.L_hei).abs().mean())}
    ec, ch = electoral_college(d, st_res.reset_index())
    ec.to_csv(out / 'long_electoral_college.csv', index=False)
    ch.to_csv(out / 'long_electoral_college_changes.csv', index=False)
    summary = {'alpha': ALPHA, 'state_years': len(d), 'excluded_state_years': len(excl),
               'balanced_panel_from_1932': bal, 'overlap_with_heideman': overlap}
    (out / 'long_summary.json').write_text(json.dumps(summary, indent=1))
    print(agg.round(3).to_string())
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:3])
