"""Run the fixed-maps model family on the 2026 races.
Usage: python -I scripts/run_models_2026.py RAW_DIR LEGACY_HTML OUT_DIR

Primary alpha = ALPHA_DEFAULT (3.92: land gets Norway's 2025 share of total weight); 1.8 (Norway's literal figure) is
kept as a reference. Columns without suffix are at 3.92; suffix _18 = alpha 1.8. See docs/METHODOLOGY_FIXED_MAPS.md.
Critical alpha = first positive alpha at which the model's winner changes, starting from the residents-only (alpha=0)
winner. Seat curves give each chamber's composition as a step function of alpha with exact break points.
"""
import sys, os, json, math, argparse, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
import numpy as np, pandas as pd
from norboard import build_2026, models as M, alaska as AK, geography
from norboard import ALPHA_NORWAY, ALPHA_DEFAULT

SUFFIX = {ALPHA_DEFAULT: '', ALPHA_NORWAY: '_18'}

def national_alpha_eq(raw, tmp):
    P = geography.county_pop_2025(f'{raw}/co-est2025-alldata.csv')
    gz = build_2026._ex(f'{raw}/2026_Gaz_counties_national.zip', os.path.join(tmp, 'gaz2'))
    A = geography.county_land_2026(os.path.join(gz, '2026_Gaz_counties_national.txt'))
    A = A[~A.index.str.startswith('72')]
    return M.alpha_for_land_share(M.NORWAY_LAMBDA, P.sum(), A.sum()), P.sum(), A.sum()

def race_rows(recs, ctx):
    rows, curves = [], {}
    U = ctx['units']; ak = ctx['ak']
    for r in recs:
        key = (r['office'], r['race'])
        u = U[key]
        row = {k: r[k] for k in ('office', 'race', 'state', 'actual_party', 'other_party', 'actual_leader', 'other_candidate', 'outcome')}
        row['actual'] = r['actual_margin']
        out = {}
        if u['kind'] in ('unopposed', 'fixed'):
            v = r['actual_margin']
            for m in ('M1', 'M4', 'M2U0', 'M2_race'):
                out[m] = v
            for al, sf in SUFFIX.items():
                for m in ('M2', 'M2U', 'M3'):
                    out[m + sf] = v
            for m in ('M2', 'M2U', 'M3'):
                out['crit_' + m] = math.inf
            out['alpha_race'] = out['lambda_race'] = math.nan
            curves[key] = lambda al, v=v: v
        elif u['kind'] == 'units':
            ok = np.isfinite(u['P']) & np.isfinite(u['A'])
            Pt, At = float(np.sum(u['P'][ok])), float(np.sum(u['A'][ok]))
            c = {m: M.lf_coefficients(u['a'], u['b'], u['V'], u['P'], u['A'], m) for m in ('M2', 'M2U', 'M3')}
            ar = M.alpha_for_land_share(M.NORWAY_LAMBDA, Pt, At)
            out.update(M1=M.lf_margin(c['M2'], 0), M4=M.lf_margin(c['M2'], math.inf), M2U0=M.lf_margin(c['M2U'], 0),
                       M2_race=M.lf_margin(c['M2'], ar), alpha_race=ar, lambda_race=M.land_share(Pt, At, ALPHA_DEFAULT))
            for al, sf in SUFFIX.items():
                for m in ('M2', 'M2U', 'M3'):
                    out[m + sf] = M.lf_margin(c[m], al)
            for m in ('M2', 'M2U', 'M3'):
                out['crit_' + m] = M.lf_critical_alpha(c[m])
            curves[key] = lambda al, cc=c['M2']: M.lf_margin(cc, al)
        elif u['kind'] == 'alaska':
            bl, hds, N = AK.contest_ballots(ak['sessions'], u['contest'])
            P, A = ak['P'], ak['A']
            Pt, At = sum(P.values()), sum(A.values())
            cache = {}
            def f(model, al, bl=bl, hds=hds, N=N, P=P, A=A, lead=u['lead_cid'], cache=cache):
                k = (model, round(float(al), 9))
                if k not in cache:
                    cache[k] = AK.signed_rcv_margin(bl, AK.ballot_weights_alpha(hds, N, P, A, model, al), lead)
                return cache[k]
            sg = AK.district_unit_signs(bl, hds, u['lead_cid'], u['other_cid'])
            cu = (sum(P[h] * s for h, s in sg.items()), sum(A[h] * s for h, s in sg.items()),
                  sum(P[h] for h in sg), sum(A[h] for h in sg))
            ar = M.alpha_for_land_share(M.NORWAY_LAMBDA, Pt, At)
            out.update(M1=f('M1', 0), M4=f('M4', 0), M2U0=M.lf_margin(cu, 0), M2_race=f('M2', ar),
                       alpha_race=ar, lambda_race=M.land_share(Pt, At, ALPHA_DEFAULT))
            for al, sf in SUFFIX.items():
                out['M2' + sf] = f('M2', al); out['M3' + sf] = f('M3', al); out['M2U' + sf] = M.lf_margin(cu, al)
            out['crit_M2'] = AK.critical_alpha_numeric(lambda al: f('M2', al))
            out['crit_M3'] = AK.critical_alpha_numeric(lambda al: f('M3', al))
            out['crit_M2U'] = M.lf_critical_alpha(cu)
            grid = (0, 0.1, 0.3, 1, 1.8, 3, 3.92, 5, 10, 30, 100, 300, 1000, 1e4)
            sgn = [np.sign(f('M2', g)) for g in grid]
            out['ak_sign_changes_on_grid'] = int(sum(x != y for x, y in zip(sgn, sgn[1:])))
            curves[key] = lambda al, f=f: f('M2', al)
        won = r['outcome'] == 'won'
        if not won:
            for k in out:
                if not k.startswith(('alpha', 'lambda', 'ak_')):
                    out[k] = math.nan
            curves[key] = None
        row.update(out)
        row['effect_population'] = out['M1'] - r['actual_margin'] if won else math.nan
        row['effect_land'] = out['M2'] - out['M1'] if won else math.nan
        if won:
            p0 = r['actual_party'] if out['M1'] >= 0 else r['other_party']
            row['winner_alpha0'] = p0
            row['winner_after_crit'] = ((r['other_party'] if p0 == r['actual_party'] else r['actual_party'])
                                        if np.isfinite(out['crit_M2']) else '')
        rows.append(row)
    return pd.DataFrame(rows), curves

def party_of(row, margin):
    return row['actual_party'] if margin >= 0 else row['other_party']

def seat_curves(df, curves, holds):
    """Exact step functions of alpha: chamber composition between consecutive critical alphas (one crossing per
    race for the linear-fractional model; Alaska checked on a grid). Evaluated at interval midpoints."""
    out = {}
    for o in ('House', 'Senate', 'Governor'):
        d = df[(df.office == o) & (df.outcome == 'won')]
        events = sorted({float(x) for x in d.crit_M2 if np.isfinite(x)})
        bounds = [0.0] + events + [math.inf]
        segs = []
        for lo, hi in zip(bounds, bounds[1:]):
            mid = (lo + hi) / 2 if np.isfinite(hi) else 10 * max(lo, 1.0)
            t = {}
            for _, r in d.iterrows():
                p = party_of(r, curves[(o, r.race)](mid))
                p = p if p in ('D', 'R') else 'O'
                t[p] = t.get(p, 0) + 1
            for v in holds[o].values():
                for p in v:
                    t[p] = t.get(p, 0) + 1
            segs.append({'alpha_from': lo, 'alpha_to': hi, 'D': t.get('D', 0), 'R': t.get('R', 0), 'O': t.get('O', 0),
                         'unresolved': int((df.office == o).sum() - len(d))})
        merged = []
        for s in segs:
            if merged and all(merged[-1][k] == s[k] for k in ('D', 'R', 'O')):
                merged[-1]['alpha_to'] = s['alpha_to']
            else:
                merged.append(s)
        out[o] = merged
    return out

def tally(df, col, hold):
    t = {}
    for _, r in df.iterrows():
        if r['outcome'] != 'won' or not np.isfinite(r[col]):
            p = 'N'
        else:
            p = party_of(r, r[col]); p = p if p in ('D', 'R') else 'O'
        t[p] = t.get(p, 0) + 1
    for v in hold.values():
        for p in v:
            t[p] = t.get(p, 0) + 1
    return t

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('raw'); ap.add_argument('legacy'); ap.add_argument('out')
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    tmp = tempfile.mkdtemp()
    recs, flags, akres, ctx = build_2026.build(a.raw, None, tmp)
    alpha_eq, Pus, Aus = national_alpha_eq(a.raw, tmp)
    df, curves = race_rows(recs, ctx)
    s = open(a.legacy, encoding='utf-8').read(); dec = json.JSONDecoder()
    hg, _ = dec.raw_decode(s, s.index('holdgov=') + 8); hs, _ = dec.raw_decode(s, s.index('holdsen=') + 8)
    holds = {'House': {}, 'Senate': hs, 'Governor': hg}
    df.to_csv(os.path.join(a.out, 'models_2026.csv'), index=False)
    cols = ['actual', 'M1', 'M2', 'M2_18', 'M2_race', 'M2U0', 'M2U', 'M2U_18', 'M3', 'M3_18', 'M4']
    summary = {'alpha_default': ALPHA_DEFAULT, 'alpha_norway': ALPHA_NORWAY, 'alpha_eq_exact': alpha_eq,
               'norway_lambda': M.NORWAY_LAMBDA, 'us_P': Pus, 'us_A_km2': Aus,
               'us_lambda_at_default': M.land_share(Pus, Aus, ALPHA_DEFAULT),
               'us_lambda_at_1.8': M.land_share(Pus, Aus, ALPHA_NORWAY),
               'alaska_sign_changes_on_grid': {r.race: int(r.ak_sign_changes_on_grid) for _, r in df.iterrows()
                                               if pd.notna(r.get('ak_sign_changes_on_grid'))},
               'seat_curves': seat_curves(df, curves, holds), 'tallies': {}, 'flips': {}}
    for o in ('House', 'Senate', 'Governor'):
        d = df[df.office == o]
        summary['tallies'][o] = {c: tally(d, c, holds[o]) for c in cols}
        summary['flips'][o] = {c: sorted(r.race for _, r in d.iterrows() if r.outcome == 'won' and np.isfinite(r[c])
                                         and party_of(r, r[c]) != party_of(r, r['actual'])) for c in cols[1:]}
    json.dump(summary, open(os.path.join(a.out, 'models_2026_summary.json'), 'w'), indent=1, default=float)
    print(json.dumps({k: summary[k] for k in summary if k not in ('flips', 'tallies')}, indent=1, default=float))

if __name__ == '__main__':
    main()
