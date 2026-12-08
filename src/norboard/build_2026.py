"""Build the 2026 race table (V10 schema) from raw inputs."""
from __future__ import annotations
import json, os, zipfile, tempfile
import numpy as np, pandas as pd, openpyxl
from . import models, geography, alaska

SCHEMA = ['race', 'office', 'state', 'actual_party', 'other_party', 'actual_leader', 'other_candidate', 'actual_margin',
          'outcome', 'weighted_margin', 'ballot_weighted_margin', 'units', 'local_vote_gap']
WHOLE_UNITS = {'county', 'parish', 'planning region'}
# Party code overrides where the source file's generic code differs from the legacy display (documented in audit)
PARTY_OVERRIDES = {('AK-AL', 'Bill Hill'): 'I'}

def _ex(zpath, tmp):
    with zipfile.ZipFile(zpath) as z:
        z.extractall(tmp)
    return tmp

def load_inputs(raw):
    races = pd.read_csv(f'{raw}/callthemap-results-2026-races.csv', dtype=str, keep_default_na=False)
    local = pd.read_csv(f'{raw}/callthemap-results-2026-counties.csv', dtype=str, keep_default_na=False)
    for c in ['votes_a', 'votes_b', 'votes_other', 'total_votes']:
        local[c] = pd.to_numeric(local[c])
    return races, local

def _orient(loc, a, b):
    va = np.where(loc.candidate_a == a, loc.votes_a, np.where(loc.candidate_b == a, loc.votes_b, np.nan))
    vb = np.where(loc.candidate_a == b, loc.votes_a, np.where(loc.candidate_b == b, loc.votes_b, np.nan))
    return va.astype(float), vb.astype(float)

def wyoming_governor(raw, tmp):
    d = _ex(f'{raw}/2026_Wyoming_General_Results.zip', os.path.join(tmp, 'wy'))
    wb = openpyxl.load_workbook(os.path.join(d, '2026 County General PbP - OFFICIAL.xlsx'), read_only=True, data_only=True)
    out = {}
    for sh in wb.sheetnames:
        rows = list(wb[sh].iter_rows(values_only=True))
        contest, hdr = rows[2], rows[3]
        gi = next(i for i, x in enumerate(contest) if x and 'Governor' in str(x))
        j = gi + 1
        while j < len(contest) and contest[j] is None and j < len(hdr) and hdr[j] is not None:
            j += 1
        tot = next(r for r in rows[4:] if r[0] and str(r[0]).strip().lower().startswith('total'))
        out[sh + ' County'] = {str(hdr[k]).replace('\n', ' ').rsplit(' (', 1)[0]: tot[k] for k in range(gi, j)}
    return out

def build(raw, processed_intersections=None, tmp=None, alpha=1.8):  # 1.8 = V10 reproduction; models use ALPHA_DEFAULT
    tmp = tmp or tempfile.mkdtemp()
    races, local = load_inputs(raw)
    gz = _ex(f'{raw}/2026_Gaz_counties_national.zip', os.path.join(tmp, 'gaz'))
    P = geography.county_pop_2025(f'{raw}/co-est2025-alldata.csv')
    A = geography.county_land_2026(os.path.join(gz, '2026_Gaz_counties_national.txt'))
    if processed_intersections is None:
        cd = _ex(f'{raw}/cd120.zip', os.path.join(tmp, 'cd'))
        ix = geography.intersections(f'{raw}/census_blocks_national.csv.gz', cd, f'{raw}/2022blockcrosswalk.csv',
                                     f'{raw}/co-est2025-alldata.csv')
    else:
        ix = pd.read_csv(processed_intersections, dtype={'fips': str, 'CDFP': str})
        ix['fips'] = ix.fips.str.zfill(5); ix['CDFP'] = ix.CDFP.str.zfill(2)
    ixP = {(f, c): p for f, c, p in zip(ix.fips, ix.CDFP, ix['pop'])}
    ixA = {(f, c): a for f, c, a in zip(ix.fips, ix.CDFP, ix['area'])}
    wy = wyoming_governor(raw, tmp)

    # Alaska
    ak = _ex(f'{raw}/CVR_Export.zip', os.path.join(tmp, 'cvr'))
    _ex(f'{raw}/ACSDT5Y2024.B01003_2026-12-08T063046.zip', os.path.join(tmp, 'acs'))
    _ex(f'{raw}/2025_Gaz_sldl_national.zip', os.path.join(tmp, 'sldl'))
    akP, akA = alaska.district_pop_area(os.path.join(tmp, 'acs', 'ACSDT5Y2024.B01003-Data.csv'),
                                        os.path.join(tmp, 'sldl', '2025_Gaz_sldl_national.txt'))
    sessions, rcv_ids, cands = alaska.parse_cvr(ak)
    akres = {race: alaska.weighted_rcv(sessions, cid, akP, akA, alpha) for cid, race in rcv_ids.items()}

    recs, flags = [], []
    units = {}  # (office, race) -> local data for the fixed-maps model family
    for (office, rid), g in races[races.office.isin(['House', 'Senate', 'Governor'])].groupby(['office', 'race_id'], sort=True):
        g = g.assign(v=pd.to_numeric(g.votes, errors='coerce')).sort_values('v', ascending=False, kind='stable')
        a = g.iloc[0]; b = g.iloc[1] if len(g) > 1 else None
        loc = local[local.race_id == rid]
        rec = dict(race=rid, office=office, state=a.state, actual_party=a.party, other_party='' if b is None else b.party,
                   actual_leader=a.candidate, other_candidate='' if b is None else b.candidate,
                   outcome=a.outcome, units=int((loc.total_votes > 0).sum()),
                   local_vote_gap=int(float(a.total_votes) - loc.total_votes.sum()) if len(loc) and a.total_votes else 0)
        if b is None:                                   # unopposed: fixed outcome
            units[(office, rid)] = {'kind': 'unopposed'}
            rec.update(actual_margin=100.0, weighted_margin=100.0, ballot_weighted_margin=100.0)
        else:
            rec['actual_margin'] = float(a.share_pct) - float(b.share_pct)
            if a.state == 'AK':
                units[(office, rid)] = {'kind': 'alaska', 'lead_cid': akres[rid]['actual']['top2'][0], 'other_cid': akres[rid]['actual']['top2'][1],
                                        'contest': next(c for c, r in rcv_ids.items() if r == rid)}
                res = akres[rid]
                name = lambda cid: cands[cid]
                if office == 'House':                    # legacy: actual = reconstructed final-round margin
                    rec['actual_margin'] = res['actual']['margin']
                    flags.append((rid, 'AK-AL actual margin is the reconstructed RCV final round, not the reported first-preference margin'))
                lead_cid = res['actual']['top2'][0]
                for key, m in [('weighted_margin', 'norwegian'), ('ballot_weighted_margin', 'ballot')]:
                    r = res[m]; rec[key] = r['margin'] if r['top2'][0] == lead_cid else -r['margin']
            elif rid == 'GOV-WY':
                c = pd.DataFrame([{'place': k, **v} for k, v in wy.items()])
                fips = [local[(local.race_id == rid) & (local.place == p)].fips.iloc[0] for p in c.place]
                V = c.drop(columns='place').drop(columns=['Overvotes', 'Undervotes']).sum(axis=1).values
                va, vb = c[a.candidate].values, c[b.candidate].values
                Pp, Aa = P.reindex(fips).values, A.reindex(fips).values
                units[(office, rid)] = {'kind': 'units', 'a': va, 'b': vb, 'V': V, 'P': Pp, 'A': Aa}
                rec['weighted_margin'] = models.norwegian_margin(va, vb, V, Pp, Aa, alpha)
                rec['ballot_weighted_margin'] = models.ballot_margin(va, vb, V, Pp, Aa, alpha)
                flags.append((rid, 'runner-up (Bextel) absent from CallTheMap county file; used official WY SoS precinct workbook'))
            elif len(loc) == 1 and np.isnan(_orient(loc, a.candidate, b.candidate)).any():
                # single unit but runner-up absent from local file: reweighting one unit cannot change shares
                rec['weighted_margin'] = rec['ballot_weighted_margin'] = rec['actual_margin']
                units[(office, rid)] = {'kind': 'fixed'}
                flags.append((rid, 'single local unit lacks runner-up; model margins set to actual (exact for one unit)'))
            else:
                if office == 'House':
                    cdfp = '00' if rid.endswith('-AL') else rid[3:]
                    Pp = np.array([ixP.get((f, cdfp), np.nan) for f in loc.fips])
                    Aa = np.array([ixA.get((f, cdfp), np.nan) for f in loc.fips])
                else:
                    loc = loc[loc.place_kind.isin(WHOLE_UNITS)]
                    Pp, Aa = P.reindex(loc.fips).values, A.reindex(loc.fips).values
                va, vb = _orient(loc, a.candidate, b.candidate)
                V = loc.total_votes.values.astype(float)
                if np.isnan(va).any() or np.isnan(vb).any() or np.isnan(Pp).any() or np.isnan(Aa).any():
                    flags.append((rid, 'some local units lack candidate or geography data'))
                units[(office, rid)] = {'kind': 'units', 'a': va, 'b': vb, 'V': V, 'P': Pp, 'A': Aa}
                rec['weighted_margin'] = models.norwegian_margin(va, vb, V, Pp, Aa, alpha)
                rec['ballot_weighted_margin'] = models.ballot_margin(va, vb, V, Pp, Aa, alpha)
                if (V == 0).any():
                    flags.append((rid, f'{int((V == 0).sum())} local rows with zero votes excluded'))
            if a.outcome != 'won':
                rec['weighted_margin'] = rec['ballot_weighted_margin'] = None
        rec['other_party'] = PARTY_OVERRIDES.get((rid, rec['other_candidate']), rec['other_party'])
        recs.append({k: rec[k] for k in SCHEMA})
    order = {'House': 0, 'Governor': 1, 'Senate': 2}
    ctx = {'units': units, 'ak': {'sessions': sessions, 'P': akP, 'A': akA}}
    return recs, flags, akres, ctx
