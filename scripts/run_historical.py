"""President (1992-2024) and Senate (1990-2024) under the fixed-maps models, 48 contiguous states.
Usage: python -I scripts/run_historical.py OUT_DIR

Inputs (data/external, see data/manifests): Heideman v1.0.0 long returns; Census county population by election year
(built by norboard.historical); 2020 block land area; National Archives certified electoral votes.
Rules:
- the deciding round is used where the source has one (stage 'runoff'); a Georgia/Louisiana contest whose leader is
  below 50% in the only round present was decided in a runoff absent from the source and is excluded;
- candidates are summed across party lines; the source's aggregated 'All other candidates' row is treated as one
  pseudo-candidate and flagged if it is in the top two;
- Electoral College: the 48 modelled states' electors go to the model winner; Maine's and Nebraska's two statewide
  electors likewise, their district electors stay as certified; Alaska, Hawaii and DC stay as certified (not modelled);
  faithless electors are ignored (pledged votes).
"""
import sys, os, json, math, re
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
import numpy as np, pandas as pd
from norboard import models as M, historical as H, nara, ALPHA_DEFAULT, ALPHA_NORWAY

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
EXT = os.path.join(ROOT, 'data', 'external')
RAW = os.path.join(ROOT, 'data', 'raw')
PARTY = {'DEM': 'D', 'REP': 'R', 'OTHER': 'O'}
STATE_PO = {'Alabama': 'AL', 'Alaska': 'AK', 'Arizona': 'AZ', 'Arkansas': 'AR', 'California': 'CA', 'Colorado': 'CO',
            'Connecticut': 'CT', 'Delaware': 'DE', 'District of Columbia': 'DC', 'Florida': 'FL', 'Georgia': 'GA',
            'Hawaii': 'HI', 'Idaho': 'ID', 'Illinois': 'IL', 'Indiana': 'IN', 'Iowa': 'IA', 'Kansas': 'KS',
            'Kentucky': 'KY', 'Louisiana': 'LA', 'Maine': 'ME', 'Maryland': 'MD', 'Massachusetts': 'MA',
            'Michigan': 'MI', 'Minnesota': 'MN', 'Mississippi': 'MS', 'Missouri': 'MO', 'Montana': 'MT',
            'Nebraska': 'NE', 'Nevada': 'NV', 'New Hampshire': 'NH', 'New Jersey': 'NJ', 'New Mexico': 'NM',
            'New York': 'NY', 'North Carolina': 'NC', 'North Dakota': 'ND', 'Ohio': 'OH', 'Oklahoma': 'OK',
            'Oregon': 'OR', 'Pennsylvania': 'PA', 'Rhode Island': 'RI', 'South Carolina': 'SC', 'South Dakota': 'SD',
            'Tennessee': 'TN', 'Texas': 'TX', 'Utah': 'UT', 'Vermont': 'VT', 'Virginia': 'VA', 'Washington': 'WA',
            'West Virginia': 'WV', 'Wisconsin': 'WI', 'Wyoming': 'WY'}
AGG = 'All other candidates'
# Contests below 50% that were nevertheless decided in the round present: Georgia lowered its runoff threshold to 45%
# after 1992, and Cleland won in 1996 with 48.9% without a runoff (FEC, Federal Elections 96; Georgia Encyclopedia).
WON_OUTRIGHT_BELOW_50 = {('senate', 1996, 'GA')}
# Runoff rounds recorded in the source under stage 'general': totals equal the official runoff results
# (GA 1992: Coverdell 635,118 v Fowler 618,774; GA 2008: Chambliss 1,228,033 v Martin 909,923).
RUNOFF_ROUND_IN_SOURCE = {('senate', 1992, 'GA'), ('senate', 2008, 'GA')}
STATE_TOTAL = {}  # (year, state, office) -> statewide votes in the source
# Kansas City, Missouri (reported apart from Jackson County) is missing from the source for President 2004-2024 and
# Senate 2004-2024 (Jackson's share of the state's votes falls from 11.5% in 2000 to 6.7%; MEDSL and the official
# totals include it). The completeness test cannot see an omission that persists in every neighbouring contest; it
# was found by the county-level comparison with MEDSL (scripts/crosscheck_medsl.py). President: Missouri is taken
# from MEDSL (CC0) for those years. Senate: no second county source, so the contests are excluded.
MEDSL_SUBSTITUTE = {('president', y, 'MO') for y in range(2004, 2025, 4)}
KANSAS_CITY_MISSING = {('senate', y, 'MO') for y in (2004, 2006, 2010, 2012, 2016, 2018, 2022, 2024)}


def medsl_rows(path, keys):
    """MEDSL county presidential rows for the (office, year, state) keys, in the source's long schema."""
    d = pd.read_csv(path, dtype={'county_fips': str})
    yrs = {k[1] for k in keys}
    sts = {k[2] for k in keys}
    d = d[d.year.isin(yrs) & d.state_po.isin(sts) & d.party.notna() & d.county_fips.notna()].copy()
    d['county_fips'] = d.county_fips.str.zfill(5).replace({'2938000': '29095', '36000': '29095'})
    tot = d[d['mode'] == 'TOTAL'].groupby(['year', 'county_fips']).size()
    d = d[np.where(d.set_index(['year', 'county_fips']).index.isin(tot.index), d['mode'] == 'TOTAL', True)]
    d = d.groupby(['year', 'state_po', 'county_fips', 'candidate', 'party'], as_index=False).candidatevotes.sum()
    return pd.DataFrame({'year': d.year, 'office': 'president', 'state_po': d.state_po, 'county_fips': d.county_fips,
                         'candidate': d.candidate.str.title(), 'party': d.party,
                         'party_group': d.party.map({'DEMOCRAT': 'DEM', 'REPUBLICAN': 'REP'}).fillna('OTHER'),
                         'votes': d.candidatevotes, 'stage': 'general', 'quality_flag': '',
                         'source': 'medsl_countypres_2000_2024'})

def contests(long):
    x = long[long.office.isin(['president', 'senate'])].copy()
    x['votes'] = x.votes.astype(float)
    for (office, year, st), g in x.groupby(['office', 'year', 'state_po'], sort=True):
        g = g[g.stage == 'runoff'] if (g.stage == 'runoff').any() else g
        yield office, int(year), st, g

SHARE = {}   # (year, office, fips) -> county share of the state total in that contest
TYPICAL = {}  # (year, office, fips) -> median share of the state total in other contests within +-4 years

def reference_shares(long):
    """County share of the state's votes, per contest, and its typical value in neighbouring contests.
    A county with missing returns shows a share far below its typical share; uniformly low turnout (runoffs,
    off-cycle dates, small military or reservation counties) does not."""
    x = long.assign(fips=long.county_fips.map(lambda f: H.RECODE.get(f, f)), votes=long.votes.astype(float))
    t = x.groupby(['year', 'office', 'state_po', 'fips']).votes.sum()
    sh = (t / t.groupby(level=[0, 1, 2]).transform('sum')).rename('share').reset_index()
    for name, members in H.CLUSTERS:
        m = sh[sh.fips.isin(members)].groupby(['year', 'office', 'state_po']).share.sum().reset_index().assign(fips=name)
        sh = pd.concat([sh, m])
    for (y, o, f), v in sh.set_index(['year', 'office', 'fips']).share.items():
        SHARE[(int(y), o, f)] = v
    by_f = sh.groupby('fips')
    for f, g in by_f:
        for _, r in g.iterrows():
            near = g[(abs(g.year - r.year) <= 4) & ~((g.year == r.year) & (g.office == r.office))]
            if len(near) >= 2:
                TYPICAL[(int(r.year), r.office, f)] = float(near.share.median())

def _name_key(s):
    """Spelling-insensitive key: 'Moran, Jerry' = 'Jerry Moran'; 'Kirsten E. Gillibrand' = 'Kirsten E Gillibrand'."""
    w = re.sub(r'[^a-z ]', ' ', str(s).lower()).split()
    return ' '.join(sorted(t for t in w if len(t) > 1 and t not in ('jr', 'sr', 'ii', 'iii')))


def canonical_names(g):
    """Merge spellings of one candidate within a contest under the most-voted spelling (the source spells some
    candidates differently by county, e.g. Kansas 2016 Senate)."""
    key = g.candidate.map(_name_key)
    best = g.groupby([key, g.candidate]).votes.sum().sort_values().groupby(level=0).tail(1)
    canon = {k: c for k, c in best.index}
    merged = key.map(canon)
    return g.assign(candidate=np.where(g.candidate.str.startswith(AGG), g.candidate, merged)), \
        int((merged != g.candidate).sum())


def race(office, year, st, g, P, A):
    stage = g.stage.iloc[0]
    g, renamed = canonical_names(g)
    g = g.assign(cand=np.where(g.candidate.str.startswith(AGG), AGG, g.candidate))
    lines = g.groupby(['cand', 'party_group']).votes.sum().reset_index()
    party = lines.sort_values('votes').groupby('cand').party_group.last().map(PARTY)
    tot = g.groupby('cand').votes.sum().sort_values(ascending=False)
    lead, run = tot.index[0], tot.index[1]
    row = {'office': office, 'year': year, 'state': st, 'stage': stage, 'leader': lead, 'runner_up': run,
           'leader_party': party[lead], 'runner_party': party[run], 'leader_share': tot.iloc[0] / tot.sum(),
           'n_candidates': len(tot), 'flags': ['candidate_spellings_merged'] if renamed else []}
    if (office, year, st) in KANSAS_CITY_MISSING:
        row['flags'].append('county_missing_in_source:Kansas_City_MO')
        row['excluded'] = True
        return row, None
    if (office, year, st) in MEDSL_SUBSTITUTE:
        row['flags'].append('returns_from_MEDSL:Kansas_City_missing_in_main_source')
    pres_total = STATE_TOTAL.get((year, st, 'president'))
    if (office == 'senate' and pres_total and (office, year, st) not in RUNOFF_ROUND_IN_SOURCE
            and tot.sum() < 0.85 * pres_total and tot.iloc[1] / tot.sum() >= 0.05):
        row['flags'].append(f'statewide_undercount:{tot.sum() / pres_total:.3f}_of_presidential_total')
        row['excluded'] = True
        return row, None
    if tot.iloc[1] / tot.sum() < 0.05:
        row['flags'].append('uncontested')
        row['excluded'] = True
        return row, None
    if AGG in (lead, run):
        row['flags'].append('aggregated_other_in_top_two')
    if g.quality_flag.fillna('').str.contains('other_candidates_aggregated').any():
        row['flags'].append('minor_candidates_aggregated')
    if (office == 'senate' and st in ('GA', 'LA') and row['leader_share'] < 0.5 and stage != 'runoff'
            and (office, year, st) not in WON_OUTRIGHT_BELOW_50):
        row['flags'].append('decided_in_runoff_not_in_source')
        row['excluded'] = True
        return row, None
    wide, Pu, Au, diag = H.build_units(g.rename(columns={'county_fips': 'fips', 'cand': 'candidate_'})
                                       .assign(candidate=lambda d: d.candidate_)[['fips', 'candidate', 'votes']], P, A)
    row['units'] = len(wide); row['clusters'] = ';'.join(diag['clusters'])
    if diag['units_missing_population'] or diag['units_missing_area']:
        row['flags'].append('units_missing_geography:' + ','.join(diag['units_missing_population'] + diag['units_missing_area']))
    V = wide.sum(axis=1).values; a = wide[lead].values; b = wide[run].values
    Pv, Av = Pu.values.astype(float), Au.values.astype(float)
    own = V / V.sum()
    typ = np.array([TYPICAL.get((year, office, u), np.nan) for u in wide.index])
    bad = H.incomplete_units(own, typ)
    if bad.any():
        share = float(Pv[bad].sum() / Pv.sum())
        row['flags'].append(f'incomplete_units:{",".join(wide.index[bad])}:pop_share={share:.3f}')
        if share > 0.01:
            row['flags'].append('excluded_incomplete_county_returns')
            row['excluded'] = True
            return row, None
    c2 = M.lf_coefficients(a, b, V, Pv, Av, 'M2'); c3 = M.lf_coefficients(a, b, V, Pv, Av, 'M3')
    row.update(actual=100 * (a.sum() - b.sum()) / V.sum(), M1=M.lf_margin(c2, 0), M2=M.lf_margin(c2, ALPHA_DEFAULT),
               M2_18=M.lf_margin(c2, ALPHA_NORWAY), M3=M.lf_margin(c3, ALPHA_DEFAULT), M4=M.lf_margin(c2, math.inf),
               crit_M2=M.lf_critical_alpha(c2), crit_M3=M.lf_critical_alpha(c3),
               lambda_race=M.land_share(np.nansum(Pv), np.nansum(Av), ALPHA_DEFAULT),
               P_total=float(np.nansum(Pv)), A_total=float(np.nansum(Av)), V_total=float(V.sum()))
    # multi-candidate envelope at the default alpha: is the weighted leader among all candidates one of the top two?
    w = Pv + ALPHA_DEFAULT * Av
    with np.errstate(divide='ignore', invalid='ignore'):
        shares = {c: float(np.nansum(w * wide[c].values / V) / np.nansum(w)) for c in wide.columns}
    top = max(shares, key=shares.get)
    if top not in (lead, run):
        row['flags'].append(f'third_candidate_leads_weighted:{top}')
    return row, (c2, a, b, V, Pv, Av)

def winner(r, m):
    return r['leader_party'] if r[m] >= 0 else r['runner_party']

def main():
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    long = pd.read_parquet(os.path.join(EXT, 'heideman_v1.0.0', 'us_county_results_long.parquet'))
    sub = long.set_index(['office', 'year', 'state_po']).index.isin(list(MEDSL_SUBSTITUTE))
    long = pd.concat([long[~sub], medsl_rows(os.path.join(EXT, 'medsl_countypres', 'countypres_2000-2024.csv'),
                                             MEDSL_SUBSTITUTE)], ignore_index=True)
    pop = pd.read_parquet(os.path.join(out, 'population.parquet')) if os.path.exists(os.path.join(out, 'population.parquet')) else None
    if pop is None:
        pop = H.population(os.path.join(EXT, 'census_popest'), os.path.join(RAW, 'co-est2025-alldata.csv'),
                           os.path.join(RAW, 'census_blocks_national.csv.gz'), os.path.join(RAW, '2022blockcrosswalk.csv'),
                           list(range(1990, 2025, 2)))
        pop.to_parquet(os.path.join(out, 'population.parquet'))
    A = H.land_area_2020(os.path.join(RAW, 'census_blocks_national.csv.gz'))
    reference_shares(long)
    for k, v in long.assign(votes=long.votes.astype(float)).groupby(['year', 'state_po', 'office']).votes.sum().items():
        STATE_TOTAL[(int(k[0]), k[1], k[2])] = float(v)
    rows, coefs = [], {}
    for office, year, st, g in contests(long):
        P = pop[pop.year == year].set_index('fips').P
        r, c = race(office, year, st, g, P, A)
        r['flags'] = ';'.join(r['flags'])  # column named 'flags' -- access as df['flags'] (DataFrame.flags clashes)
        rows.append(r)
        if c is not None:
            coefs[(office, year, st)] = c
    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(out, 'races_pres_senate.csv'), index=False)

    # Electoral College
    ev = pd.concat(nara.electoral_votes(open(os.path.join(EXT, 'nara_ec', f'ec_{y}.html'), encoding='utf-8').read(), y)
                   for y in range(1992, 2025, 4))
    ev['state'] = ev.state.str.replace(r'[\d\*]+$', '', regex=True).str.strip().map(STATE_PO)
    ec = {}
    for y in range(1992, 2025, 4):
        e = ev[ev.year == y].set_index('state')
        pres = df[(df.office == 'president') & (df.year == y) & (df.get('excluded') != True)].set_index('state')
        cert_winner = {s: max(('D', 'R', 'O'), key=lambda p: e.loc[s, p]) for s in e.index}

        def tally(win):  # win(state) -> party for modelled states
            t = {'D': 0, 'R': 0, 'O': 0}
            for s in e.index:
                n = int(e.loc[s, 'ev'])
                if s not in pres.index:
                    t[cert_winner[s]] += n                     # AK, HI, DC (and any excluded state): certified
                elif s in ('ME', 'NE'):
                    for p in ('D', 'R', 'O'):                  # district electors as certified
                        t[p] += int(e.loc[s, p]) - (2 if p == cert_winner[s] else 0)
                    t[win(s)] += 2                             # statewide electors to the model winner
                else:
                    t[win(s)] += n
            return t

        ec[y] = {m: tally(lambda s, m=m: winner(pres.loc[s], m)) for m in ('M1', 'M2', 'M2_18', 'M3', 'M4')}
        ec[y]['actual'] = tally(lambda s: cert_winner[s])   # pledged electors of each state's certified winner
        ec[y]['certified'] = {p: int(e[p].sum()) for p in ('D', 'R', 'O')}
        ec[y]['winner_mismatch_vs_certified'] = [s for s in pres.index if s not in ('ME', 'NE')
                                                 and winner(pres.loc[s], 'actual') != cert_winner[s]]
        # electoral-vote critical alpha: first alpha at which the M2 Electoral College winner differs from alpha=0
        st = ec[y]['steps_M2'] if 'steps_M2' in ec[y] else None
        events = sorted({float(x) for x in pres.crit_M2 if np.isfinite(x)})
        steps, prev = [], None
        for lo, hi in zip([0.0] + events, events + [math.inf]):
            mid = (lo + hi) / 2 if np.isfinite(hi) else 10 * max(lo, 1)
            t = tally(lambda s: pres.loc[s, 'leader_party'] if M.lf_margin(coefs[('president', y, s)][0], mid) >= 0
                      else pres.loc[s, 'runner_party'])
            if t != prev:
                steps.append({'alpha_from': lo, **t}); prev = t
        ec[y]['steps_M2'] = steps
    # Senate seats won per cycle (regular contests in the source)
    sen = {}
    for y, d in df[(df.office == 'senate') & (df.get('excluded') != True)].groupby('year'):
        sen[int(y)] = {m: d.apply(lambda r: winner(r, m), axis=1).value_counts().to_dict() for m in ('actual', 'M1', 'M2', 'M2_18', 'M3', 'M4')}
        sen[int(y)]['excluded'] = df[(df.office == 'senate') & (df.year == y) & (df.get('excluded') == True)].state.tolist()
    json.dump({'electoral_college': ec, 'senate': sen}, open(os.path.join(out, 'historical_summary.json'), 'w'), indent=1, default=float)
    print('races', len(df), 'excluded', int((df.get('excluded') == True).sum()))

if __name__ == '__main__':
    main()
