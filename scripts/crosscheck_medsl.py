"""Cross-check the presidential series against MEDSL county returns 2000-2024 (CC0, doi:10.7910/DVN/VOQCHQ).

Recomputes S_P, S_A, the land effect and the state winners at alpha = 0 and 3.92 from MEDSL, with the same
population, land and county harmonisation as run_historical.py, and compares them with the Heideman-based results.

Usage: python -I scripts/crosscheck_medsl.py WORK_DIR
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from norboard import historical as H  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
ALPHA = 3.92
SKIP = {'AK', 'HI', 'DC'}
FIPS_FIX = {'2938000': '29095', '36000': '29095'}   # Kansas City, MO (coded both ways), reported apart from Jackson County


def medsl_county(path):
    d = pd.read_csv(path, dtype={'county_fips': str})
    # drop rows that are not candidate votes (2024: 'TOTAL VOTES CAST', undervotes, overvotes, spoiled)
    d = d[d.county_fips.notna() & d.party.notna() & ~d.state_po.isin(SKIP)].copy()
    d['fips'] = d.county_fips.str.zfill(5)
    mo = d.state_po == 'MO'
    d.loc[mo, 'fips'] = d.loc[mo, 'fips'].replace(FIPS_FIX)
    # use TOTAL rows where a county has them, otherwise the sum over voting modes
    has_total = d[d['mode'] == 'TOTAL'].groupby(['year', 'fips']).size()
    d = d.set_index(['year', 'fips'])
    keep = np.where(d.index.isin(has_total.index), d['mode'] == 'TOTAL', True)
    d = d[keep].reset_index()
    d['p'] = d.party.where(d.party.isin(['DEMOCRAT', 'REPUBLICAN']), 'OTHER')
    w = d.pivot_table(index=['year', 'state_po', 'fips'], columns='p', values='candidatevotes', aggfunc='sum',
                      fill_value=0).reset_index()
    return w


def main(work):
    work = Path(work)
    w = medsl_county(ROOT / 'data/external/medsl_countypres/countypres_2000-2024.csv')
    pop = pd.read_parquet(work / 'hist/population.parquet')
    A = H.land_area_2020(str(ROOT / 'data/raw/census_blocks_national.csv.gz'))
    rows = []
    for (y, st), g in w.groupby(['year', 'state_po']):
        q = pop[pop.year == y]
        P = pd.Series(q.P.values, index=q.fips)
        long = g.melt(id_vars='fips', value_vars=['DEMOCRAT', 'REPUBLICAN', 'OTHER'], var_name='candidate',
                      value_name='votes')
        wide, Pu, Au, diag = H.build_units(long, P, A)
        if diag['units_missing_population'] or diag['units_missing_area'] or Pu.isna().any():
            rows.append({'year': y, 'state': st, 'problem': json.dumps(diag)})
            continue
        V = wide.sum(axis=1)
        ok = V > 0
        m = 100 * (wide.REPUBLICAN - wide.DEMOCRAT)[ok] / V[ok]
        Pu, Au = Pu[ok], Au[ok]
        SP, SA = (Pu * m).sum() / Pu.sum(), (Au * m).sum() / Au.sum()
        lam = ALPHA * Au.sum() / (Pu.sum() + ALPHA * Au.sum())
        rows.append({'year': y, 'state': st, 'actual': 100 * (wide.REPUBLICAN.sum() - wide.DEMOCRAT.sum()) / V.sum(),
                     'S_P': SP, 'S_A': SA, 'G': SA - SP, 'L': lam * (SA - SP), 'M2': (1 - lam) * SP + lam * SA})
    m = pd.DataFrame(rows)
    m.to_csv(work / 'trend/medsl_state_year.csv', index=False, float_format='%.6g')
    h = pd.read_csv(work / 'trend/trend_contests.csv')
    h = h[h.office == 'president'].rename(columns={'rd_actual': 'actual', 'rd_M1': 'S_P', 'rd_M2': 'M2', 'rd_M4': 'S_A'})
    o = m.dropna(subset=['G']).merge(h[['year', 'state', 'actual', 'S_P', 'S_A', 'M2', 'G', 'L']],
                                     on=['year', 'state'], suffixes=('_medsl', '_hei'))
    res = {'state_years_medsl': int(m.G.notna().sum()), 'not_built': m[m.G.isna()][['year', 'state']]
           .to_dict('records'), 'compared': len(o)}
    for k in ['actual', 'S_P', 'S_A', 'G', 'M2']:
        dlt = (o[k + '_medsl'] - o[k + '_hei']).abs()
        res[k] = {'mean_abs_diff': float(dlt.mean()), 'max_abs_diff': float(dlt.max()),
                  'max_at': o.loc[dlt.idxmax(), ['year', 'state']].tolist()}
    for k in ['actual', 'S_P', 'M2']:
        dis = o[np.sign(o[k + '_medsl']) != np.sign(o[k + '_hei'])]
        res[f'winner_differs_{k}'] = dis[['year', 'state', k + '_medsl', k + '_hei']].round(3).to_dict('records')
    big = o.assign(d=(o.G_medsl - o.G_hei).abs()).sort_values('d', ascending=False).head(8)
    res['largest_G_differences'] = big[['year', 'state', 'G_medsl', 'G_hei', 'd']].round(3).to_dict('records')
    (work / 'trend/medsl_crosscheck.json').write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps(res, indent=1, default=str))


if __name__ == '__main__':
    main(sys.argv[1])
