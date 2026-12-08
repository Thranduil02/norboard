"""Run the fixed-maps model family on the 2026 races.
Usage: python -I scripts/run_models_2026.py RAW_DIR LEGACY_HTML OUT_DIR

Models (existing districts and offices kept; see docs/METHODOLOGY_FIXED_MAPS.md):
  M1 population, M2 Norwegian (primary), M2U county-unit, M3 ballot weighting, M4 land only,
at alpha = 1.8 (Norway's figure), at the US alpha giving land Norway's 2024 share of total weight, and (M2 only) at a
per-race alpha giving land that share within each race. Critical alpha = first positive alpha at which the winner flips.
"""
import sys, os, json, math, argparse
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
import numpy as np, pandas as pd
from norboard import build_2026, models as M, alaska as AK, geography

ALPHA_NO = 1.8

def national_alpha_eq(raw, tmp):
    P = geography.county_pop_2025(f'{raw}/co-est2025-alldata.csv')
    gz = build_2026._ex(f'{raw}/2026_Gaz_counties_national.zip', os.path.join(tmp, 'gaz2'))
    A = geography.county_land_2026(os.path.join(gz, '2026_Gaz_counties_national.txt'))
    A = A[~A.index.str.startswith('72')]
    return M.alpha_for_land_share(M.NORWAY_LAMBDA, P.sum(), A.sum()), P.sum(), A.sum()

def race_rows(recs, ctx, alpha_eq):
    rows = []
    U = ctx['units']; ak = ctx['ak']
    for r in recs:
        u = U[(r['office'], r['race'])]
        row = {k: r[k] for k in ('office', 'race', 'state', 'actual_party', 'other_party', 'actual_leader', 'other_candidate', 'outcome')}
        row['actual'] = r['actual_margin']
        out = {}
        if u['kind'] in ('unopposed', 'fixed'):
            v = r['actual_margin']
            for k in ('M1', 'M2', 'M2_eq', 'M2_race', 'M2U0', 'M2U', 'M2U_eq', 'M3', 'M3_eq', 'M4'):
                out[k] = v
            for k in ('crit_M2', 'crit_M2U', 'crit_M3'):
                out[k] = math.inf
            out['alpha_race'] = out['lambda_race_1.8'] = math.nan
        elif u['kind'] == 'units':
            ok = np.isfinite(u['P']) & np.isfinite(u['A'])
            Pt, At = float(np.sum(u['P'][ok])), float(np.sum(u['A'][ok]))
            c2, cu, c3 = (M.lf_coefficients(u['a'], u['b'], u['V'], u['P'], u['A'], m) for m in ('M2', 'M2U', 'M3'))
            ar = M.alpha_for_land_share(M.NORWAY_LAMBDA, Pt, At)
            out.update(M1=M.lf_margin(c2, 0), M2=M.lf_margin(c2, ALPHA_NO), M2_eq=M.lf_margin(c2, alpha_eq),
                       M2_race=M.lf_margin(c2, ar), M2U0=M.lf_margin(cu, 0), M2U=M.lf_margin(cu, ALPHA_NO), M2U_eq=M.lf_margin(cu, alpha_eq),
                       M3=M.lf_margin(c3, ALPHA_NO), M3_eq=M.lf_margin(c3, alpha_eq), M4=M.lf_margin(c2, math.inf),
                       crit_M2=M.lf_critical_alpha(c2), crit_M2U=M.lf_critical_alpha(cu), crit_M3=M.lf_critical_alpha(c3),
                       alpha_race=ar, **{'lambda_race_1.8': M.land_share(Pt, At, ALPHA_NO)})
        elif u['kind'] == 'alaska':
            bl, hds, N = AK.contest_ballots(ak['sessions'], u['contest'])
            P, A = ak['P'], ak['A']
            Pt, At = sum(P.values()), sum(A.values())
            f = lambda model, al: AK.signed_rcv_margin(bl, AK.ballot_weights_alpha(hds, N, P, A, model, al), u['lead_cid'])
            sg = AK.district_unit_signs(bl, hds, u['lead_cid'], u['other_cid'])
            cu = (sum(P[h] * s for h, s in sg.items()), sum(A[h] * s for h, s in sg.items()),
                  sum(P[h] for h in sg), sum(A[h] for h in sg))
            ar = M.alpha_for_land_share(M.NORWAY_LAMBDA, Pt, At)
            out.update(M1=f('M1', 0), M2=f('M2', ALPHA_NO), M2_eq=f('M2', alpha_eq), M2_race=f('M2', ar),
                       M2U0=M.lf_margin(cu, 0), M2U=M.lf_margin(cu, ALPHA_NO), M2U_eq=M.lf_margin(cu, alpha_eq),
                       M3=f('M3', ALPHA_NO), M3_eq=f('M3', alpha_eq), M4=f('M4', 0),
                       crit_M2=AK.critical_alpha_numeric(lambda al: f('M2', al)), crit_M2U=M.lf_critical_alpha(cu),
                       crit_M3=AK.critical_alpha_numeric(lambda al: f('M3', al)),
                       alpha_race=ar, **{'lambda_race_1.8': M.land_share(Pt, At, ALPHA_NO)})
        if r['outcome'] != 'won':
            for k in out:
                if not k.startswith(('alpha', 'lambda')):
                    out[k] = math.nan
        row.update(out)
        # decomposition of the Norwegian-model change: residents-vs-voters effect, then land effect
        row['effect_population'] = out['M1'] - r['actual_margin'] if r['outcome'] == 'won' else math.nan
        row['effect_land'] = out['M2'] - out['M1'] if r['outcome'] == 'won' else math.nan
        rows.append(row)
    return pd.DataFrame(rows)

def party(row, col):
    if row['outcome'] != 'won' or not np.isfinite(row[col]):
        return 'N'
    return row['actual_party'] if row[col] >= 0 else row['other_party']

def tally(df, col, hold):
    t = {}
    for _, r in df.iterrows():
        p = party(r, col); p = p if p in ('D', 'R', 'N') else 'O'
        t[p] = t.get(p, 0) + 1
    for v in hold.values():
        for p in v:
            t[p] = t.get(p, 0) + 1
    return t

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('raw'); ap.add_argument('legacy'); ap.add_argument('out')
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    import tempfile
    tmp = tempfile.mkdtemp()
    recs, flags, akres, ctx = build_2026.build(a.raw, None, tmp)
    alpha_eq, Pus, Aus = national_alpha_eq(a.raw, tmp)
    df = race_rows(recs, ctx, alpha_eq)
    df.to_csv(os.path.join(a.out, 'models_2026.csv'), index=False)
    s = open(a.legacy, encoding='utf-8').read()
    dec = json.JSONDecoder()
    hg, _ = dec.raw_decode(s, s.index('holdgov=') + 8); hs, _ = dec.raw_decode(s, s.index('holdsen=') + 8)
    holds = {'House': {}, 'Senate': hs, 'Governor': hg}
    cols = ['actual', 'M1', 'M2', 'M2_eq', 'M2_race', 'M2U0', 'M2U', 'M2U_eq', 'M3', 'M3_eq', 'M4']
    summary = {'norway_lambda': M.NORWAY_LAMBDA, 'us_P': Pus, 'us_A_km2': Aus, 'us_lambda_at_1.8': M.land_share(Pus, Aus, 1.8),
               'alpha_eq': alpha_eq, 'tallies': {}, 'flips': {}}
    for o in ('House', 'Senate', 'Governor'):
        d = df[df.office == o]
        summary['tallies'][o] = {c: tally(d, c, holds[o]) for c in cols}
        summary['flips'][o] = {c: sorted(r.race for _, r in d.iterrows()
                                         if party(r, c) not in ('N', party(r, 'actual'))) for c in cols[1:]}
    json.dump(summary, open(os.path.join(a.out, 'models_2026_summary.json'), 'w'), indent=1, default=float)
    print(json.dumps({k: v for k, v in summary.items() if k != 'flips'}, indent=1, default=float))
    for o in summary['flips']:
        for c, v in summary['flips'][o].items():
            print(o, c, len(v), v)

if __name__ == '__main__':
    main()
