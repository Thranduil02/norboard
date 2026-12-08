"""Certified electoral votes by state from the National Archives (archives.gov/electoral-college/<year>)."""
from __future__ import annotations
import re
from io import StringIO
import pandas as pd

def _party_map(summary: pd.DataFrame):
    m = {}
    for row in (0, 1):  # President, Main Opponent
        for cell in summary.iloc[row, 1:]:
            g = re.match(r'(.+?)\s*\[([A-Z])\]', str(cell))
            if g:
                m[g.group(1).strip()] = g.group(2)
    return m

def _surname(n):
    toks = [t for t in re.sub(r'[,.]', ' ', n).split() if t not in ('Jr', 'Sr', 'II', 'III')]
    return toks[-1]

def electoral_votes(html: str, year: int) -> pd.DataFrame:
    tabs = pd.read_html(StringIO(html))
    pm = _party_map(tabs[0])
    t = tabs[1]
    header = t.iloc[0].tolist()
    t = t.iloc[1:].copy()
    t.columns = range(t.shape[1])
    pres_cols = [i for i, c in enumerate(t.columns) if str(tabs[1].columns[i]).startswith('For President')]
    out = []
    for _, r in t.iterrows():
        st = str(r[0]).strip()
        if not st or st.lower().startswith('total'):
            continue
        ev = str(r[1]).replace(',', '').strip()
        if not ev.isdigit():
            continue  # footnote rows
        rec = {'year': year, 'state': st, 'ev': int(ev)}
        for i in pres_cols:
            name = str(header[i]).split(',')[0].strip()
            party = next((p for n, p in pm.items() if _surname(n) in name), 'O')
            v = str(r[i]).strip()
            n = 0 if v in ('-', '', 'nan') else int(v)
            rec[party] = rec.get(party, 0) + n
        out.append(rec)
    df = pd.DataFrame(out).fillna(0)
    for p in ('D', 'R', 'O'):
        if p not in df:
            df[p] = 0
    return df
