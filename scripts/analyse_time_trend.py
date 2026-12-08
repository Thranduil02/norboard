"""Time trend of the land effect, President 1992-2024 and Senate 1990-2024.

Uses the exact identity M2 = (1 - lam) M1 + lam M4, so the land effect is
L = M2 - M1 = lam * G, with G = M4 - M1 the gap between the area-weighted and the
population-weighted margin. All margins are Republican minus Democratic, in
percentage points; only contests whose top two are a Democrat and a Republican
enter the trend.

Usage: python -I scripts/analyse_time_trend.py HIST_DIR OUT_DIR
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ALPHA = 3.92


def load(hist):
    d = pd.read_csv(Path(hist) / 'races_enriched.csv', dtype={'year': int, 'state': str})
    d = d[d['excluded'].isna()].copy()
    dr = d[d.leader_party.isin(['D', 'R']) & d.runner_party.isin(['D', 'R'])
           & (d.leader_party != d.runner_party)].copy()
    s = np.where(dr.leader_party == 'R', 1.0, -1.0)
    for m in ['actual', 'M1', 'M2', 'M4']:
        dr['rd_' + m] = s * dr[m]
    assert np.allclose(dr.rd_M1, dr.RD_M1) and np.allclose(dr.rd_M2, dr.RD_M2)
    dr['lam'] = dr.lambda_race
    dr['G'] = dr.rd_M4 - dr.rd_M1
    dr['L'] = dr.rd_M2 - dr.rd_M1
    dr['R_res'] = dr.rd_M1 - dr.rd_actual          # residents-versus-voters effect
    assert np.allclose(dr.L, dr.lam * dr.G, atol=1e-9)
    dr['rho'] = dr.P_total / dr.A_total
    dr['reversible'] = np.sign(dr.rd_M1) != np.sign(dr.rd_M4)   # some alpha changes the winner
    dr['flip_default'] = np.sign(dr.rd_M1) != np.sign(dr.rd_M2)
    return d, dr


def by_year(dr):
    g = dr.groupby(['office', 'year'])
    out = g.agg(n=('state', 'size'), lam=('lam', 'mean'), G=('G', 'mean'), G_med=('G', 'median'),
                L=('L', 'mean'), R_res=('R_res', 'mean'), share_G_pos=('G', lambda x: (x > 0).mean()),
                reversible=('reversible', 'sum'), flips=('flip_default', 'sum'))
    w = dr.assign(wL=dr.L * dr.P_total, wG=dr.G * dr.P_total)
    pw = w.groupby(['office', 'year'])[['wL', 'wG', 'P_total']].sum()
    out['L_popw'] = pw.wL / pw.P_total
    out['G_popw'] = pw.wG / pw.P_total
    return out.reset_index()


def decompose(dr, office, y0, y1):
    """Exact midpoint split of the mean change in L between two years over states present in both."""
    a = dr[(dr.office == office) & (dr.year == y0)].set_index('state')
    b = dr[(dr.office == office) & (dr.year == y1)].set_index('state')
    s = a.index.intersection(b.index)
    a, b = a.loc[s], b.loc[s]
    dL = (b.L - a.L).mean()
    gap = (0.5 * (a.lam + b.lam) * (b.G - a.G)).mean()
    share = (0.5 * (a.G + b.G) * (b.lam - a.lam)).mean()
    assert abs(dL - gap - share) < 1e-9
    return {'office': office, 'from': y0, 'to': y1, 'states': len(s), 'dL': dL,
            'from_gap': gap, 'from_lambda': share,
            'L_if_lambda_fixed_at_start': (a.lam * b.G).mean()}


def within_state_slope(dr, office):
    """Slope of G per decade with state fixed effects; SE clustered by state."""
    x = dr[dr.office == office].copy()
    x['t'] = (x.year - 2008) / 10.0
    x['tc'] = x.t - x.groupby('state').t.transform('mean')
    x['Gc'] = x.G - x.groupby('state').G.transform('mean')
    beta = (x.tc * x.Gc).sum() / (x.tc ** 2).sum()
    e = x.Gc - beta * x.tc
    meat = (x.assign(s=x.tc * e).groupby('state').s.sum() ** 2).sum()
    k = x.state.nunique()
    se = np.sqrt(meat) / (x.tc ** 2).sum() * np.sqrt(k / (k - 1))
    return {'office': office, 'slope_G_per_decade': beta, 'se': se, 'states': k, 'n': len(x)}


def figures(dr, yr, out):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    ink, ink2, grid = '#191919', '#666666', '#e7e7e7'
    plt.rcParams.update({'font.size': 8, 'axes.edgecolor': '#c2c2c2', 'axes.labelcolor': ink2,
                         'xtick.color': ink2, 'ytick.color': ink2, 'axes.spines.top': False,
                         'axes.spines.right': False, 'font.family': 'serif', 'pdf.fonttype': 42})
    blue, orange = '#257de0', '#f47230'

    # Figure 1: mean land effect, mean gap, mean lambda by year
    fig, ax = plt.subplots(1, 3, figsize=(7.0, 2.3), constrained_layout=True)
    for off, c, lab in [('president', blue, 'President'), ('senate', orange, 'Senate')]:
        y = yr[yr.office == off]
        ax[0].plot(y.year, y.L, color=c, lw=2, marker='o', ms=3.5, label=lab)
        ax[1].plot(y.year, y.G, color=c, lw=2, marker='o', ms=3.5)
        ax[2].plot(y.year, 100 * y.lam, color=c, lw=2, marker='o', ms=3.5)
    ax[0].set_ylabel('points towards R')
    ax[0].set_title('Land effect $\\lambda G$', color=ink, fontsize=9)
    ax[1].set_title('Gap $G = S_A - S_P$', color=ink, fontsize=9)
    ax[2].set_title('Land share $\\lambda$ (%)', color=ink, fontsize=9)
    ax[1].set_ylabel('points towards R')
    for a in ax:
        a.grid(axis='y', color=grid, lw=0.6)
        a.set_xticks([1992, 2000, 2008, 2016, 2024])
    ax[0].legend(frameon=False)
    fig.savefig(out / 'fig_trend.pdf')
    plt.close(fig)

    # Figure 2: gap by state and presidential year (diverging, R positive)
    p = dr[dr.office == 'president'].pivot(index='state', columns='year', values='G')
    p = p.loc[p.mean(axis=1).sort_values().index]
    fig, ax = plt.subplots(figsize=(3.6, 7.2), constrained_layout=True)
    lim = np.nanpercentile(np.abs(p.values), 98)
    im = ax.imshow(p.values, aspect='auto', cmap='RdBu_r', vmin=-lim, vmax=lim, interpolation='nearest')
    ax.set_yticks(range(len(p)), p.index, fontsize=5.5)
    ax.set_xticks(range(p.shape[1]), [str(c)[2:] for c in p.columns], fontsize=6.5)
    ax.tick_params(length=0)
    for sp in ax.spines.values():
        sp.set_visible(False)
    cb = fig.colorbar(im, ax=ax, shrink=0.5, pad=0.02)
    cb.set_label('$G$, points (R positive)', fontsize=7)
    cb.ax.tick_params(labelsize=6)
    fig.savefig(out / 'fig_gap_heatmap.pdf')
    plt.close(fig)


def main(hist, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    d, dr = load(hist)
    yr = by_year(dr)
    yr.to_csv(out / 'trend_by_year.csv', index=False, float_format='%.6g')
    dr[['office', 'year', 'state', 'lam', 'G', 'L', 'R_res', 'rd_actual', 'rd_M1', 'rd_M2', 'rd_M4',
        'rho', 'crit_M2', 'reversible', 'flip_default']].to_csv(out / 'trend_contests.csv', index=False,
                                                                 float_format='%.6g')
    res = {
        'alpha': ALPHA,
        'contests_kept': int(len(d)),
        'contests_DR': int(len(dr)),
        'contests_not_DR': d[~d.index.isin(dr.index)][['office', 'year', 'state', 'leader', 'runner_up']]
        .to_dict('records'),
        # Senate: compare each seat class with itself, so the set of states is the same
        'decomposition': [decompose(dr, 'president', 1992, 2024), decompose(dr, 'senate', 1990, 2020),
                          decompose(dr, 'senate', 1994, 2024), decompose(dr, 'senate', 1992, 2022)],
        'within_state_slope': [within_state_slope(dr, 'president'), within_state_slope(dr, 'senate')],
    }
    (out / 'trend_summary.json').write_text(json.dumps(res, indent=1, default=float))
    figures(dr, yr, out)
    print(yr.round(3).to_string())
    print(json.dumps(res['decomposition'], indent=1, default=float))
    print(json.dumps(res['within_state_slope'], indent=1, default=float))


if __name__ == '__main__':
    main(*sys.argv[1:3])
