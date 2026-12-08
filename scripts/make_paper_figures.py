"""Figures for the paper draft.

Usage: python -I scripts/make_paper_figures.py WORK_DIR FIG_DIR
WORK_DIR holds trend/ (analyse_time_trend.py) and long/ (run_long_series.py).
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

INK, INK2, GRID = '#191919', '#666666', '#e7e7e7'
BLUE, ORANGE = '#257de0', '#f47230'
plt.rcParams.update({'font.size': 8, 'axes.edgecolor': '#c2c2c2', 'axes.labelcolor': INK2, 'xtick.color': INK2,
                     'ytick.color': INK2, 'axes.spines.top': False, 'axes.spines.right': False,
                     'font.family': 'serif', 'pdf.fonttype': 42, 'axes.titlesize': 9, 'axes.titlecolor': INK})


def long_run(work, fig):
    a = pd.read_csv(work / 'long/long_by_year.csv')
    t = pd.read_csv(work / 'trend/trend_by_year.csv')
    t = t[(t.office == 'president') & (t.year == 2024)]
    f, ax = plt.subplots(1, 3, figsize=(7.0, 2.3), constrained_layout=True)
    early, main = a[a.year < 1932], a[a.year >= 1932]
    for i, (col, ttl, scale) in enumerate([('G', 'Gap $G=S_A-S_P$ (points)', 1),
                                           ('lam', 'Land share $\\lambda$ (%)', 100),
                                           ('L', 'Land effect $\\lambda G$ (points)', 1)]):
        x = ax[i]
        x.plot(early.year, scale * early[col], color=BLUE, lw=1, ls=':', marker='o', ms=3, mfc='white')
        x.plot(main.year, scale * main[col], color=BLUE, lw=2, marker='o', ms=3.5)
        x.plot(t.year, scale * t[col], color=BLUE, lw=0, marker='s', ms=4, mfc='white')
        x.axhline(0, color='#c2c2c2', lw=0.8)
        x.set_title(ttl)
        x.grid(axis='y', color=GRID, lw=0.6)
        x.set_xticks([1900, 1932, 1964, 1996, 2024])
    f.savefig(fig / 'fig_long_run.pdf')
    plt.close(f)


def offices(work, fig):
    t = pd.read_csv(work / 'trend/trend_by_year.csv')
    f, ax = plt.subplots(1, 2, figsize=(7.0, 2.3), constrained_layout=True)
    for off, c, lab in [('president', BLUE, 'President'), ('senate', ORANGE, 'Senate')]:
        y = t[t.office == off]
        ax[0].plot(y.year, y.G, color=c, lw=2, marker='o', ms=3.5, label=lab)
        ax[1].plot(y.year, y.L, color=c, lw=2, marker='o', ms=3.5, label=lab)
    ax[0].set_title('Gap $G$ (points towards R)')
    ax[1].set_title('Land effect $\\lambda G$ at $\\alpha=3.92$ (points towards R)')
    for x in ax:
        x.grid(axis='y', color=GRID, lw=0.6)
        x.set_xticks([1990, 1998, 2006, 2014, 2022])
    ax[1].legend(frameon=False, loc='upper left')
    f.savefig(fig / 'fig_offices.pdf')
    plt.close(f)


def heatmap(work, fig):
    d = pd.read_csv(work / 'long/long_state_year.csv')
    d = d[d.year >= 1932]
    p = d.pivot(index='state', columns='year', values='G')
    order = p.loc[:, [c for c in p.columns if c >= 2008]].mean(axis=1).sort_values().index
    p = p.loc[order]
    f, ax = plt.subplots(figsize=(7.0, 6.2), constrained_layout=True)
    lim = 40
    cmap = matplotlib.colormaps['RdBu_r'].copy()
    cmap.set_bad('#efefef')
    im = ax.imshow(np.ma.masked_invalid(p.values), aspect='auto', cmap=cmap, vmin=-lim, vmax=lim,
                   interpolation='nearest')
    ax.set_yticks(range(len(p)), p.index, fontsize=5.5)
    ax.set_xticks(range(p.shape[1]), [str(c) for c in p.columns], fontsize=6, rotation=90)
    ax.tick_params(length=0)
    for sp in ax.spines.values():
        sp.set_visible(False)
    cb = f.colorbar(im, ax=ax, shrink=0.4, pad=0.01, extend='both')
    cb.set_label('$G$, points (positive: land more Republican than residents)', fontsize=7)
    cb.ax.tick_params(labelsize=6)
    f.savefig(fig / 'fig_gap_heatmap.pdf')
    plt.close(f)


def main(work, fig):
    work, fig = Path(work), Path(fig)
    fig.mkdir(parents=True, exist_ok=True)
    long_run(work, fig)
    offices(work, fig)
    heatmap(work, fig)


if __name__ == '__main__':
    main(*sys.argv[1:3])
