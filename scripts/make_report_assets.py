"""Figures and LaTeX tables for the full analysis report and the paper (all offices, 1900-2026, apportionment).

Usage: python -I scripts/make_report_assets.py WORK_DIR OUT_DIR   (OUT_DIR gets figures/ and tables/)
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

INK, INK2, GRID = '#191919', '#666666', '#e7e7e7'
COL = {'president': '#257de0', 'senate': '#f47230', 'governor': '#2a9d6f', 'house': '#8a5cc2'}
LAB = {'president': 'President', 'senate': 'Senate', 'governor': 'Governor', 'house': 'House'}
RED, BLUE = '#c0392b', '#2166ac'
plt.rcParams.update({'font.size': 8, 'axes.edgecolor': '#c2c2c2', 'axes.labelcolor': INK2, 'xtick.color': INK2,
                     'ytick.color': INK2, 'axes.spines.top': False, 'axes.spines.right': False,
                     'font.family': 'serif', 'pdf.fonttype': 42, 'axes.titlesize': 9, 'axes.titlecolor': INK})


def _grid(ax):
    ax.grid(axis='y', color=GRID, lw=0.6)
    ax.axhline(0, color='#c2c2c2', lw=0.8)


def fig_offices_long(y, fig):
    f, ax = plt.subplots(1, 3, figsize=(7.0, 2.4), constrained_layout=True)
    for o in ('president', 'senate', 'governor'):
        g = y[(y.office == o) & (y.year <= 2020)]
        r = y[(y.office == o) & (y.year > 2020)]
        for i, col in enumerate(['G', 'L', 'lam']):
            sc = 100 if col == 'lam' else 1
            ax[i].plot(g.year, sc * g[col], color=COL[o], lw=1.4, label=LAB[o])
            ax[i].plot(r.year, sc * r[col], color=COL[o], lw=0, marker='o', ms=3.5, mfc='white')
    h = y[y.office == 'house']
    ax[0].plot(h.year, h.G, color=COL['house'], lw=0, marker='D', ms=4, label='House (2026)')
    ax[1].plot(h.year, h.L, color=COL['house'], lw=0, marker='D', ms=4)
    ax[0].set_title('Gap $G=S_A-S_P$ (points towards R)')
    ax[1].set_title('Land effect $\\lambda G$ at $\\alpha=3.92$')
    ax[2].set_title('Land share $\\lambda$ (%)')
    for a in ax:
        _grid(a)
        a.set_xticks([1900, 1940, 1980, 2020])
    ax[0].legend(frameon=False, fontsize=7)
    f.savefig(fig / 'fig_all_offices.pdf')
    plt.close(f)


def fig_flips(s, fig):
    f, ax = plt.subplots(1, 3, figsize=(7.0, 2.2), constrained_layout=True, sharey=True)
    for i, o in enumerate(('president', 'senate', 'governor')):
        r = pd.DataFrame(s['flips_by_decade'][o])
        ax[i].bar(r.decade - 2, r.to_R, width=4, color=RED, label='to Republican')
        ax[i].bar(r.decade + 2, r.to_D, width=4, color=BLUE, label='to Democrat')
        ax[i].set_title(LAB[o])
        ax[i].grid(axis='y', color=GRID, lw=0.6)
        ax[i].set_xticks([1900, 1940, 1980, 2020])
    ax[0].set_ylabel('contests changed by land')
    ax[0].legend(frameon=False, fontsize=7)
    f.savefig(fig / 'fig_flips_decade.pdf')
    plt.close(f)


def fig_apportionment(work, fig):
    a = pd.read_csv(work / 'app/apportionment_by_state.csv')
    s = json.load(open(work / 'app/apportionment_summary.json'))
    yrs = sorted(int(k) for k in s if k.isdigit())
    e = pd.read_csv(work / 'app/apportionment_electoral_college.csv')
    f, ax = plt.subplots(1, 2, figsize=(7.0, 2.4), constrained_layout=True)
    ax[0].plot(yrs, [s[str(y)]['seats_moved_3.92'] for y in yrs], color=COL['house'], lw=2, marker='o', ms=3.5,
               label='$\\alpha=3.92$')
    ax[0].plot(yrs, [s[str(y)]['seats_moved_matched'] for y in yrs], color=INK2, lw=1.2, ls='--', marker='o', ms=3,
               mfc='white', label='land share matched to Norway (9.5%)')
    ax[0].set_title('House seats moved between states')
    ax[0].legend(frameon=False, fontsize=7)
    sh = e['alpha_3.92_R'] - e.actual_R
    ax[1].bar(e.year, sh, width=2.6, color=np.where(sh >= 0, RED, BLUE))
    ax[1].set_title('Electors gained by the Republican, $\\alpha=3.92$')
    for x in ax:
        _grid(x)
    f.savefig(fig / 'fig_apportionment.pdf')
    plt.close(f)


def fig_heat(d, office, fig, start):
    x = d[(d.office == office) & (d.source == 'Algara-Amlani') & (d.year >= start)]
    x = x.assign(year=x.year + x.year % 2).groupby(['state', 'year']).G.mean().unstack()   # two-year cycles
    x = x.loc[x.loc[:, [c for c in x.columns if c >= 2000]].mean(axis=1).sort_values().index]
    f, ax = plt.subplots(figsize=(7.0, 6.2), constrained_layout=True)
    cmap = matplotlib.colormaps['RdBu_r'].copy()
    cmap.set_bad('#efefef')
    im = ax.imshow(np.ma.masked_invalid(x.values), aspect='auto', cmap=cmap, vmin=-40, vmax=40,
                   interpolation='nearest')
    ax.set_yticks(range(len(x)), x.index, fontsize=5.5)
    step = max(1, len(x.columns) // 30)
    ax.set_xticks(range(0, x.shape[1], step), [str(c) for c in x.columns[::step]], fontsize=6, rotation=90)
    ax.tick_params(length=0)
    for sp in ax.spines.values():
        sp.set_visible(False)
    cb = f.colorbar(im, ax=ax, shrink=0.4, pad=0.01, extend='both')
    cb.set_label('$G$, points (positive: land more Republican than residents)', fontsize=7)
    f.savefig(fig / f'fig_heat_{office}.pdf')
    plt.close(f)


def tab(rows, head, align):
    return ('\\begin{tabular}{' + align + '}\n\\toprule\n' + ' & '.join(head) + ' \\\\\n\\midrule\n'
            + '\n'.join(' & '.join(map(str, r)) + ' \\\\' for r in rows) + '\n\\bottomrule\n\\end{tabular}\n')


def tables(work, d, s, out):
    # coverage
    o = pd.read_csv(work / 'long/long_offices_contests.csv')
    o = o[(o.office == 'governor') | (o.year >= 1914)]
    p = pd.read_csv(work / 'long/long_state_year.csv')
    pe = pd.read_csv(work / 'long/long_excluded.csv')
    rows = [['President', '1900--2020', len(p) + len(pe), len(p), int((pe.excluded == 'county set differs from 2020').sum()),
             int(pe.excluded.str.startswith('counties created').sum()), int(pe.excluded.str.startswith('county returns').sum()), 0]]
    for off in ('senate', 'governor'):
        x = o[o.office == off]
        e = x.excluded.fillna('')
        used = x.G.notna() & ~x.third_party_lead.fillna(False).astype(bool)
        rows.append([LAB[off], f'{int(x.year.min())}--2020', len(x), int(used.sum()),
                     int((e == 'county set differs from 2020').sum()), int(e.str.startswith('counties created').sum()),
                     int(e.str.startswith('incomplete').sum()), int((e == 'uncontested').sum())])
    (out / 'tab_coverage.tex').write_text(tab(rows, ['Office', 'Years', 'Contests', 'Used', 'County set',
                                                     'New counties', 'Incomplete', 'Uncontested'], 'llrrrrrr'))
    # era means
    rows = []
    for off in ('president', 'senate', 'governor', 'house'):
        for r in s['era_means'][off]:
            lo, hi = r['year'].strip('(]').split(', ')
            first = int(d[d.office == off].year.min())
            a0, a1 = max(int(float(lo)) + 1, first), min(int(float(hi)), 2026)
            rows.append([LAB[off], str(a0) if a0 == a1 else f'{a0}--{a1}', r['n'], f"{r['G']:.1f}",
                         f"{100 * r['lam']:.1f}", f"{r['L']:.2f}"])
    (out / 'tab_eras.tex').write_text(tab(rows, ['Office', 'Years', 'Contests', '$\\bar G$', '$\\bar\\lambda$ (\\%)',
                                                 '$\\bar L$'], 'llrrrr'))
    # breaks and slopes
    rows = []
    for off in ('president', 'senate', 'governor'):
        b, sl = s['breaks'][off], s['slopes'][off]
        rows.append([LAB[off], f"{sl['before_1996'][0]:+.2f} $\\pm$ {sl['before_1996'][1]:.2f}",
                     f"{sl['from_1996'][0]:+.2f} $\\pm$ {sl['from_1996'][1]:.2f}", b['break_year'],
                     f"{b['break_90pct_bootstrap'][0]}--{b['break_90pct_bootstrap'][1]}"])
    (out / 'tab_breaks.tex').write_text(tab(rows, ['Office', 'Slope to 1996', 'Slope from 1996', 'Break year',
                                                   '90\\% interval'], 'lllrl'))
    # apportionment by census
    a = json.load(open(work / 'app/apportionment_summary.json'))
    rows = []
    for y in sorted(int(k) for k in a if k.isdigit()):
        v = a[str(y)]
        g = ', '.join(f'{p}~+{int(n)}' for p, n in v['gainers'][:5])
        l_ = ', '.join(f'{p}~{int(n)}' for p, n in v['losers'][:5])
        rows.append([y, f"{100 * v['lambda_3.92']:.1f}", v['seats_moved_3.92'], f"{v['alpha_matched']:.2f}",
                     v['seats_moved_matched'], g, l_])
    (out / 'tab_apportionment.tex').write_text(tab(rows, ['Census', '$\\lambda$ (\\%)', 'Moved', '$\\alpha_{9.5\\%}$',
                                                          'Moved', 'Largest gains ($\\alpha=3.92$)', 'Largest losses'],
                                                   'lrrrrll'))
    # electoral college under apportionment
    e = pd.read_csv(work / 'app/apportionment_electoral_college.csv')
    crit = a['critical_alpha_ec_grid_0.1_to_100']
    f = lambda r, k: f"{int(r[k + '_D'])}--{int(r[k + '_R'])}" + (f"--{int(r[k + '_O'])}" if r[k + '_O'] else '')
    rows = [[int(r.year), f(r, 'actual'), f(r, 'alpha_1.8'), f'\\textbf{{{f(r, "alpha_3.92")}}}',
             f(r, 'alpha_lambda_matched'), '---' if crit[str(int(r.year))] is None else f"{crit[str(int(r.year))]:.1f}"]
            for _, r in e.iterrows()]
    (out / 'tab_ec_apportionment.tex').write_text(tab(rows, ['Year', 'Pledged', '$\\alpha=1.8$', '$\\alpha=3.92$',
                                                             '$\\lambda=9.5\\%$', '$\\alpha$ at change'], 'llllll'))
    # every land-caused change, by office (appendix)
    for off in ('president', 'senate', 'governor', 'house'):
        x = d[(d.office == off) & d.flip].sort_values(['year', 'state'])
        rows = [[int(r.year), r.state + (' (sp.)' if r.special else ''), f'{r.S_P:+.2f}', f'{r.M2:+.2f}',
                 f'{r.crit_alpha:.2f}', r.flip_to] for r in x.itertuples()]
        (out / f'tab_flips_{off}.tex').write_text(
            '\\begin{longtable}{llrrrl}\n\\toprule\nYear & State & Residents & $\\alpha=3.92$ & $\\alpha^*$ & To \\\\\n'
            '\\midrule\n\\endhead\n' + '\n'.join(' & '.join(map(str, r)) + ' \\\\' for r in rows)
            + '\n\\bottomrule\n\\end{longtable}\n')


def main(work, outdir):
    work, outdir = Path(work), Path(outdir)
    fig, tabs = outdir / 'figures', outdir / 'tables'
    fig.mkdir(parents=True, exist_ok=True)
    tabs.mkdir(parents=True, exist_ok=True)
    d = pd.read_csv(work / 'all/all_contests.csv')
    # two-year cycles (odd-year contests join the next even year); cycles with fewer than 8 contests are not plotted
    cyc = d.assign(year=d.year + d.year % 2).groupby(['office', 'year'])
    y = cyc.agg(n=('state', 'size'), G=('G', 'mean'), L=('L', 'mean'), lam=('lam', 'mean')).reset_index()
    y = y[(y.n >= 8) | (y.office == 'house')]
    y.to_csv(work / 'all/all_by_cycle.csv', index=False, float_format='%.6g')
    s = json.load(open(work / 'all/all_summary.json'))
    fig_offices_long(y, fig)
    fig_flips(s, fig)
    fig_apportionment(work, fig)
    fig_heat(d, 'senate', fig, 1914)
    fig_heat(d, 'governor', fig, 1900)
    tables(work, d, s, tabs)


if __name__ == '__main__':
    main(*sys.argv[1:3])
