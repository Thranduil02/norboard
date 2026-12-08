"""LaTeX tables for the paper draft, generated from the pipeline outputs (no hand-typed numbers).

Usage: python -I scripts/make_paper_tables.py WORK_DIR TABLE_DIR
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd


def ev(x):
    s = f"{x['D']}--{x['R']}"
    return s + (f"--{x['O']}" if x.get('O') else '')


def winner(x, total):
    for k in 'DRO':
        if x.get(k, 0) * 2 > total:
            return k
    return None


def ec_recent(work):
    e = json.load(open(work / 'hist/historical_summary.json'))['electoral_college']
    rows = []
    for y in sorted(e):
        r = e[y]
        tot = sum(r['certified'].values())
        w0 = winner(r['steps_M2'][0], tot)
        crit = next((s['alpha_from'] for s in r['steps_M2'][1:] if winner(s, tot) != w0), None)
        c = '---' if crit is None else (f'{crit:,.0f}' if crit >= 100 else f'{crit:.2f}')
        rows.append(f"{y} & {ev(r['actual'])} & {ev(r['M1'])} & {ev(r['M2_18'])} & \\textbf{{{ev(r['M2'])}}} & "
                    f"{ev(r['M4'])} & {c} \\\\")
    return ('\\begin{tabular}{lllllll}\n\\toprule\n'
            'Year & Pledged & Residents & $\\alpha=1.8$ & $\\alpha=3.92$ & Land only & $\\alpha$ at change \\\\\n'
            '\\midrule\n' + '\n'.join(rows) + '\n\\bottomrule\n\\end{tabular}\n')


def ec_long(work):
    e = pd.read_csv(work / 'long/long_electoral_college.csv')
    rows = []
    for _, r in e.iterrows():
        f = lambda k: f"{int(r[k + '_D'])}--{int(r[k + '_R'])}" + (f"--{int(r[k + '_O'])}" if r[k + '_O'] else '')
        rows.append(f"{int(r.year)} & {f('certified')} & {f('M1')} & \\textbf{{{f('M2')}}} & "
                    f"{int(r.electors_kept_certified)} \\\\")
    return ('\\begin{tabular}{lllll}\n\\toprule\n'
            'Year & Pledged & Residents & $\\alpha=3.92$ & Electors held fixed \\\\\n\\midrule\n'
            + '\n'.join(rows) + '\n\\bottomrule\n\\end{tabular}\n')


def senate(work):
    s = json.load(open(work / 'hist/historical_summary.json'))['senate']
    rows = []
    for y in sorted(s):
        r = s[y]
        f = lambda k: ev({'D': r[k].get('D', 0), 'R': r[k].get('R', 0), 'O': r[k].get('O', 0)})
        rows.append(f"{y} & {f('actual')} & {f('M1')} & \\textbf{{{f('M2')}}} & {f('M4')} & "
                    f"{len(r.get('excluded', []))} \\\\")
    return ('\\begin{tabular}{llllll}\n\\toprule\n'
            'Cycle & Actual & Residents & $\\alpha=3.92$ & Land only & Excluded \\\\\n\\midrule\n'
            + '\n'.join(rows) + '\n\\bottomrule\n\\end{tabular}\n')


def _decomp(d, y0, y1, states=None):
    a = d[d.year == y0].set_index('state')
    b = d[d.year == y1].set_index('state')
    s = a.index.intersection(b.index)
    if states is not None:
        s = s.intersection(states)
    a, b = a.loc[s], b.loc[s]
    return len(s), (b.L - a.L).mean(), (0.5 * (a.lam + b.lam) * (b.G - a.G)).mean(), \
        (0.5 * (a.G + b.G) * (b.lam - a.lam)).mean()


def decomposition(work):
    t = json.load(open(work / 'trend/trend_summary.json'))['decomposition']
    rows = []
    for r in t:
        lab = 'President' if r['office'] == 'president' else 'Senate (same seat class)'
        rows.append((lab, r['from'], r['to'], r['states'], r['dL'], r['from_gap'], r['from_lambda']))
    d = pd.read_csv(work / 'long/long_state_year.csv')
    bal = json.load(open(work / 'long/long_summary.json'))['balanced_panel_from_1932']
    rows.append(('President, long series', 1936, 1996, *_decomp(d, 1936, 1996, bal)))
    rows.append(('President, long series', 1996, 2020, *_decomp(d, 1996, 2020, bal)))
    rows.append(('President, long series', 1936, 2020, *_decomp(d, 1936, 2020, bal)))
    body = '\n'.join(f'{a} & {b}--{c} & {n} & {x:+.2f} & {g:+.2f} & {l:+.2f} \\\\' for a, b, c, n, x, g, l in rows)
    return ('\\begin{tabular}{llrrrr}\n\\toprule\n'
            'Office & Years & States & $\\Delta\\bar L$ & from $\\Delta G$ & from $\\Delta\\lambda$ \\\\\n\\midrule\n'
            + body + '\n\\bottomrule\n\\end{tabular}\n')


def _holder(seg, total):
    for k in ('D', 'R', 'O'):
        if seg.get(k, 0) * 2 > total:
            return k
    return 'none'


def y2026(work):
    s = json.load(open(work / 'out_models/models_2026_summary.json'))
    labels = [('actual', 'Actual'), ('M1', 'Residents, no land'), ('M2', '$\\alpha=3.92$'),
              ('M3', 'Ballot weighting, $\\alpha=3.92$'), ('M4', 'Land only')]
    rows = []
    for k, lab in labels:
        cells = []
        for o in ('House', 'Senate', 'Governor'):
            t = s['tallies'][o][k]
            c = f"{t.get('D', 0)}--{t.get('R', 0)}"
            if t.get('O'):
                c += f"--{t['O']}"
            cells.append(c)
        rows.append(f"{lab} & " + ' & '.join(cells) + ' \\\\')
    thr = []
    for o in ('House', 'Senate', 'Governor'):
        cur = s['seat_curves'][o]
        tot = sum(v for kk, v in cur[0].items() if kk in ('D', 'R', 'O', 'unresolved'))
        h0 = _holder(cur[0], tot)
        ch = next((seg['alpha_from'] for seg in cur[1:] if _holder(seg, tot) != h0), None)
        thr.append('---' if ch is None else f'{ch:.2f}')
    rows.append('\\midrule\nMajority changes at $\\alpha$ & ' + ' & '.join(thr) + ' \\\\')
    return ('\\begin{tabular}{llll}\n\\toprule\nModel & House & Senate & Governors \\\\\n\\midrule\n'
            + '\n'.join(rows) + '\n\\bottomrule\n\\end{tabular}\n')


def main(work, out):
    work, out = Path(work), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    (out / 'tab_ec_recent.tex').write_text(ec_recent(work))
    (out / 'tab_ec_long.tex').write_text(ec_long(work))
    (out / 'tab_senate.tex').write_text(senate(work))
    (out / 'tab_decomposition.tex').write_text(decomposition(work))
    (out / 'tab_2026.tex').write_text(y2026(work))


if __name__ == '__main__':
    main(*sys.argv[1:3])
