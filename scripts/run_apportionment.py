"""House seats and electors under a Norwegian base: apportion the House between states on P + alpha * A, censuses
1910-2020, with the method the United States used at each census, and recount every Electoral College 1912-2024
with each state's actual pledged winner.

Usage: python -I scripts/run_apportionment.py OUT_DIR
"""
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from norboard import apportion as AP, historical as H, nara  # noqa: E402
from norboard.models import NORWAY_LAMBDA  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
EXT, RAW = ROOT / 'data/external', ROOT / 'data/raw'
ALPHAS = {'alpha_1.8': 1.8, 'alpha_3.92': 3.92}
CENSUS = [(1910, 'webster', 433), (1930, 'webster', 435)] + [(y, 'huntington_hill', 435) for y in range(1940, 2021, 10)]
STATE_FIPS = {'Alabama': '01', 'Alaska': '02', 'Arizona': '04', 'Arkansas': '05', 'California': '06', 'Colorado': '08',
              'Connecticut': '09', 'Delaware': '10', 'Florida': '12', 'Georgia': '13', 'Hawaii': '15', 'Idaho': '16',
              'Illinois': '17', 'Indiana': '18', 'Iowa': '19', 'Kansas': '20', 'Kentucky': '21', 'Louisiana': '22',
              'Maine': '23', 'Maryland': '24', 'Massachusetts': '25', 'Michigan': '26', 'Minnesota': '27',
              'Mississippi': '28', 'Missouri': '29', 'Montana': '30', 'Nebraska': '31', 'Nevada': '32',
              'New Hampshire': '33', 'New Jersey': '34', 'New Mexico': '35', 'New York': '36',
              'North Carolina': '37', 'North Dakota': '38', 'Ohio': '39', 'Oklahoma': '40', 'Oregon': '41',
              'Pennsylvania': '42', 'Rhode Island': '44', 'South Carolina': '45', 'South Dakota': '46',
              'Tennessee': '47', 'Texas': '48', 'Utah': '49', 'Vermont': '50', 'Virginia': '51', 'Washington': '53',
              'West Virginia': '54', 'Wisconsin': '55', 'Wyoming': '56', 'District of Columbia': '11'}
PO = {'Alabama': 'AL', 'Alaska': 'AK', 'Arizona': 'AZ', 'Arkansas': 'AR', 'California': 'CA', 'Colorado': 'CO',
      'Connecticut': 'CT', 'Delaware': 'DE', 'Florida': 'FL', 'Georgia': 'GA', 'Hawaii': 'HI', 'Idaho': 'ID',
      'Illinois': 'IL', 'Indiana': 'IN', 'Iowa': 'IA', 'Kansas': 'KS', 'Kentucky': 'KY', 'Louisiana': 'LA',
      'Maine': 'ME', 'Maryland': 'MD', 'Massachusetts': 'MA', 'Michigan': 'MI', 'Minnesota': 'MN',
      'Mississippi': 'MS', 'Missouri': 'MO', 'Montana': 'MT', 'Nebraska': 'NE', 'Nevada': 'NV', 'New Hampshire': 'NH',
      'New Jersey': 'NJ', 'New Mexico': 'NM', 'New York': 'NY', 'North Carolina': 'NC', 'North Dakota': 'ND',
      'Ohio': 'OH', 'Oklahoma': 'OK', 'Oregon': 'OR', 'Pennsylvania': 'PA', 'Rhode Island': 'RI',
      'South Carolina': 'SC', 'South Dakota': 'SD', 'Tennessee': 'TN', 'Texas': 'TX', 'Utah': 'UT', 'Vermont': 'VT',
      'Virginia': 'VA', 'Washington': 'WA', 'West Virginia': 'WV', 'Wisconsin': 'WI', 'Wyoming': 'WY',
      'District of Columbia': 'DC'}
SPLIT = {(1960, 'AL'), (1960, 'MS')} | {(y, 'ME') for y in range(1972, 2025, 4)} | {(y, 'NE') for y in range(1992, 2025, 4)}
ELECTOR_CORRECTIONS = {(1960, 'AL'): (5, 0, 6), (1960, 'MS'): (0, 0, 8)}


def census_table():
    d = pd.read_csv(EXT / 'census_apportionment/apportionment.csv', thousands=',')
    d = d[(d['Geography Type'] == 'State') & d['Number of Representatives'].notna()].copy()
    d['reps'] = d['Number of Representatives'].astype(int)
    # apportionment population = average per representative x representatives (exact for 2020 from Table 1)
    d['P_app'] = d['Average Apportionment Population Per Representative'] * d.reps
    t = pd.read_excel(EXT / 'census_apportionment/apportionment-2020-table01.xlsx', header=None, skiprows=4).iloc[:, :2]
    t.columns = ['Name', 'P']
    p20 = {str(k).strip(): v for k, v in zip(t.Name, t.P) if isinstance(v, (int, float)) and v == v}
    m = d.Year == 2020
    d.loc[m, 'P_app'] = d.loc[m, 'Name'].map(p20)
    return d


def apportionments(area):
    d = census_table()
    rows, checks = [], {}
    for y, meth, seats in CENSUS:
        x = d[d.Year == y]
        if y == 1910:                                   # Arizona and New Mexico got one seat each by statute
            x = x[~x.Name.isin(['Arizona', 'New Mexico'])]
        P = dict(zip(x.Name, x.P_app))
        A = {s: area[STATE_FIPS[s]] for s in P}
        actual = dict(zip(x.Name, x.reps))
        rep = AP.apportion(P, seats, meth)
        checks[y] = sum(rep[s] != actual[s] for s in P)
        res = {'P0': rep}
        lam_nat = {}
        for k, a in ALPHAS.items():
            res[k] = AP.apportion({s: P[s] + a * A[s] for s in P}, seats, meth)
            lam_nat[k] = a * sum(A.values()) / (sum(P.values()) + a * sum(A.values()))
        a_eq = NORWAY_LAMBDA / (1 - NORWAY_LAMBDA) * sum(P.values()) / sum(A.values())
        res['alpha_lambda_matched'] = AP.apportion({s: P[s] + a_eq * A[s] for s in P}, seats, meth)
        for s in P:
            rows.append({'census': y, 'state': s, 'po': PO[s], 'P': P[s], 'A_km2': A[s], 'actual': actual[s],
                         **{k: v[s] for k, v in res.items()}, 'alpha_matched': a_eq,
                         **{f'lambda_{k}': v for k, v in lam_nat.items()}})
        if y == 1910:
            for s in ('Arizona', 'New Mexico'):
                rows.append({'census': y, 'state': s, 'po': PO[s], 'P': np.nan, 'A_km2': area[STATE_FIPS[s]],
                             'actual': 1, 'P0': 1, 'alpha_1.8': 1, 'alpha_3.92': 1, 'alpha_lambda_matched': 1,
                             'alpha_matched': a_eq, 'note': 'statutory seat'})
    return pd.DataFrame(rows), checks


def census_for(year):
    if year <= 1928:
        return 1910                                    # no reapportionment after 1920
    return 10 * ((year - 1) // 10)


def winners():
    """Pledged electors per state and election: (state, D, R, O)."""
    s = pd.read_stata(EXT / 'algara_amlani/1868_2020_presvote.dta')
    s = s[(s.state != 'US') & s.year.between(1912, 1988) & (s.totev > 0)].copy()
    s[['dev', 'rev', 'oev']] = s[['dev', 'rev', 'oev']].fillna(0)
    for (y, k), v in ELECTOR_CORRECTIONS.items():
        s.loc[(s.year == y) & (s.state == k), ['dev', 'rev', 'oev']] = v
    out = [(int(r.year), r.state, int(r.dev), int(r.rev), int(r.oev)) for r in s.itertuples()]
    for y in range(1992, 2025, 4):
        e = pd.DataFrame(nara.electoral_votes(open(EXT / f'nara_ec/ec_{y}.html', encoding='utf-8').read(), y))
        out += [(y, PO[re.sub(r'[^A-Za-z ]', '', r.state).strip()], int(r.D), int(r.R), int(r.O)) for r in e.itertuples()]
    return pd.DataFrame(out, columns=['year', 'po', 'D', 'R', 'O'])


def electoral_college(app, w):
    rows, states = [], []
    for y, g in w.groupby('year'):
        a = app[app.census == census_for(y)].set_index('po')
        tot = {}
        for k in ['actual', 'P0', 'alpha_1.8', 'alpha_3.92', 'alpha_lambda_matched']:
            t = {'D': 0, 'R': 0, 'O': 0}
            for r in g.itertuples():
                old = r.D + r.R + r.O
                win = max((r.D, 'D'), (r.R, 'R'), (r.O, 'O'))[1]
                if r.po == 'DC' or r.po not in a.index:
                    t['D'] += r.D; t['R'] += r.R; t['O'] += r.O
                    continue
                new = a.at[r.po, k] + 2
                if (y, r.po) in SPLIT:                 # keep the split; the change in size goes to the plurality
                    t['D'] += r.D; t['R'] += r.R; t['O'] += r.O
                    t[win] += new - old
                else:
                    t[win] += new
                if k == 'alpha_3.92':
                    states.append({'year': y, 'po': r.po, 'winner': win, 'actual_ev': a.at[r.po, 'actual'] + 2,
                                   'norway_ev': new})
            tot.update({f'{k}_{p}': v for p, v in t.items()})
        rows.append({'year': y, 'census': census_for(y), **tot})
    return pd.DataFrame(rows), pd.DataFrame(states)


def critical_scan(area, w, grid):
    """Smallest alpha on the grid at which each election's majority winner differs from the actual-base winner."""
    d = census_table()
    bases = {}
    for y, meth, seats in CENSUS:
        x = d[d.Year == y]
        if y == 1910:
            x = x[~x.Name.isin(['Arizona', 'New Mexico'])]
        bases[y] = (dict(zip(x.Name, x.P_app)), {s: area[STATE_FIPS[s]] for s in x.Name}, meth, seats)
    cache = {}

    def seats_at(cy, a):
        if (cy, a) not in cache:
            P, A, meth, seats = bases[cy]
            r = AP.apportion({s: P[s] + a * A[s] for s in P}, seats, meth)
            r = {PO[s]: v for s, v in r.items()}
            if cy == 1910:
                r.update({'AZ': 1, 'NM': 1})
            cache[(cy, a)] = r
        return cache[(cy, a)]

    def winner(y, a):
        g = w[w.year == y]
        r = seats_at(census_for(y), a)
        t = {'D': 0, 'R': 0, 'O': 0}
        for x in g.itertuples():
            win = max((x.D, 'D'), (x.R, 'R'), (x.O, 'O'))[1]
            if x.po not in r:
                t['D'] += x.D; t['R'] += x.R; t['O'] += x.O
                continue
            new = r[x.po] + 2
            if (y, x.po) in SPLIT:
                t['D'] += x.D; t['R'] += x.R; t['O'] += x.O
                t[win] += new - (x.D + x.R + x.O)
            else:
                t[win] += new
        tot = sum(t.values())
        return next((k for k, v in t.items() if 2 * v > tot), 'none')

    out = {}
    for y in sorted(w.year.unique()):
        w0 = winner(y, 0.0)
        out[int(y)] = next((float(a) for a in grid if winner(y, a) != w0), None)
    return out


def main(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    blk_area = H.land_area_2020(str(RAW / 'census_blocks_national.csv.gz'))
    area = blk_area.groupby(blk_area.index.str[:2]).sum()
    app, checks = apportionments(area)
    assert all(v == 0 for v in checks.values()), checks      # the actual apportionments are reproduced exactly
    app.to_csv(out / 'apportionment_by_state.csv', index=False, float_format='%.6g')
    w = winners()
    ec, st = electoral_college(app, w)
    ec.to_csv(out / 'apportionment_electoral_college.csv', index=False)
    st.to_csv(out / 'apportionment_ec_states.csv', index=False)
    summ = {'reproduced_actual_apportionments': {str(k): v == 0 for k, v in checks.items()},
            'critical_alpha_ec_grid_0.1_to_100': critical_scan(area, w, np.round(np.arange(0.1, 100.01, 0.1), 2))}
    for y, g in app.groupby('census'):
        diff = (g['alpha_3.92'] - g.actual)
        summ[str(y)] = {'seats_moved_3.92': int(diff[diff > 0].sum()),
                        'gainers': g.loc[diff > 0].assign(d=diff).sort_values('d', ascending=False)[['po', 'd']]
                        .values.tolist(),
                        'losers': g.loc[diff < 0].assign(d=diff).sort_values('d')[['po', 'd']].values.tolist(),
                        'lambda_3.92': float(g['lambda_alpha_3.92'].dropna().iloc[0]),
                        'alpha_matched': float(g.alpha_matched.iloc[0]),
                        'seats_moved_matched': int((g.alpha_lambda_matched - g.actual).clip(lower=0).sum())}
    (out / 'apportionment_summary.json').write_text(json.dumps(summ, indent=1, default=float))
    print(json.dumps(summ, indent=0, default=float)[:3000])
    print(ec.to_string())


if __name__ == '__main__':
    main(sys.argv[1])
