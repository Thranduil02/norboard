"""Alaska ranked-choice reconstruction from the Dominion CVR export, with ballots weighted before tabulation.

Conventions (chosen because they reproduce legacy V10 AK-AL to <0.002 pp; NOT verified against certified rounds):
- only marks with IsVote=True count (ambiguous marks ignored); no adjudicated ('Modified') sessions exist in the export;
- a rank with two or more candidates is an overvote: the ballot becomes inactive when it is reached;
- two consecutive skipped ranks make the ballot inactive; repeated rankings of an eliminated candidate are skipped;
- single last-place elimination until a candidate exceeds half of the active (weighted) ballots;
- margin = (top - second) / active ballots in the final round;
- geography: the state House district on the ballot type (BallotTypeContestManifest); 265-266 sessions without one
  receive unit weight (ballot model) or (P_tot + alpha*A_tot)/N_assigned (Norwegian model);
- Norwegian weight per ballot in district d: (P_d + alpha*A_d)/N_d with N_d = ballots with any vote in the contest.
"""
from __future__ import annotations
import collections, glob, os, json
from multiprocessing import Pool
import numpy as np
import pandas as pd

RCV_CONTESTS = {'U.S. Representative': 'AK-AL', 'U.S. Senator': 'SEN-AK', 'Governor / Lieutenant Governor': 'GOV-AK'}

def _load(path):
    with open(path, 'rb') as f:
        return json.loads(f.read().decode('utf-8-sig'))

def _parse_file(args):
    path, hd_by_bt, rcv_ids = args
    out = []
    for s in _load(path)['Sessions']:
        v = s['Modified'] if s.get('Modified') and s['Modified'].get('IsCurrent') else s['Original']
        hds = hd_by_bt.get(v.get('BallotTypeId'), ())
        rec = {'hd': hds[0] if len(hds) == 1 else None, 'r': {}}
        for card in v.get('Cards', []):
            for c in card.get('Contests', []):
                if c['Id'] in rcv_ids:
                    byr, mx = collections.defaultdict(set), 0
                    for m in c.get('Marks', []):
                        mx = max(mx, m['Rank'])
                        if m['IsVote']:
                            byr[m['Rank']].add(m['CandidateId'])
                    rec['r'][c['Id']] = [None if not byr.get(k) else (next(iter(byr[k])) if len(byr[k]) == 1 else 'OV')
                                         for k in range(1, mx + 1)]
        out.append(rec)
    return out

def parse_cvr(cvr_dir, processes=None):
    cm = _load(os.path.join(cvr_dir, 'ContestManifest.json'))['List']
    hd_contest = {x['Id']: int(x['Description'].split()[-1]) for x in cm if x['Description'].startswith('House District')}
    rcv_ids = {x['Id']: RCV_CONTESTS[x['Description']] for x in cm if x['Description'] in RCV_CONTESTS}
    btc = _load(os.path.join(cvr_dir, 'BallotTypeContestManifest.json'))['List']
    hd_by_bt = collections.defaultdict(set)
    for x in btc:
        if x['ContestId'] in hd_contest:
            hd_by_bt[x['BallotTypeId']].add(hd_contest[x['ContestId']])
    hd_by_bt = {k: tuple(sorted(v)) for k, v in hd_by_bt.items()}
    cands = {x['Id']: x['Description'] for x in _load(os.path.join(cvr_dir, 'CandidateManifest.json'))['List']}
    files = sorted(glob.glob(os.path.join(cvr_dir, 'CvrExport_*.json')))
    with Pool(processes) as p:
        sessions = [r for chunk in p.map(_parse_file, [(f, hd_by_bt, set(rcv_ids)) for f in files], chunksize=8) for r in chunk]
    return sessions, rcv_ids, cands

def tabulate(ballots, weights):
    cont = {c for b in ballots for c in b if c not in (None, 'OV')}
    rounds = []
    while True:
        t = collections.defaultdict(float)
        for b, w in zip(ballots, weights):
            skips = 0
            for c in b:
                if c is None:
                    skips += 1
                    if skips >= 2:
                        break
                    continue
                skips = 0
                if c == 'OV':
                    break
                if c in cont:
                    t[c] += w
                    break
        rounds.append(dict(t))
        srt = sorted(t.items(), key=lambda kv: -kv[1])
        tot = sum(t.values())
        if len(srt) <= 2 or srt[0][1] > tot / 2:
            return rounds
        cont.discard(srt[-1][0])

def district_pop_area(acs_csv, gaz_sldl_txt):
    acs = pd.read_csv(acs_csv, skiprows=[1])
    acs['hd'] = acs.NAME.str.extract(r'District (\d+)').astype(int)
    gz = pd.read_csv(gaz_sldl_txt, sep='|', dtype=str)
    gz = gz[gz.USPS == 'AK']
    gz['hd'] = gz.NAME.str.extract(r'District (\d+)').astype(int)
    return dict(zip(acs.hd, acs.B01003_001E.astype(float))), dict(zip(gz.hd, gz.ALAND.astype(float) / 1e6))

def weighted_rcv(sessions, contest_id, P, A, alpha=1.8):
    bl, hds = [], []
    for s in sessions:
        r = s['r'].get(contest_id)
        if r is not None:
            bl.append(r); hds.append(s['hd'])
    N = collections.Counter(h for b, h in zip(bl, hds) if any(x is not None for x in b))
    Nas = sum(v for k, v in N.items() if k is not None)
    Pt, At = sum(P.values()), sum(A.values())
    W = {
        'actual': np.ones(len(bl)),
        'ballot': np.array([1.0 if h is None else 1 + alpha * A[h] / P[h] for h in hds]),
        'norwegian': np.array([(Pt + alpha * At) / Nas if h is None else (P[h] + alpha * A[h]) / N[h] for h in hds]),
    }
    out = {}
    for k, w in W.items():
        rounds = tabulate(bl, w)
        fin = sorted(rounds[-1].items(), key=lambda kv: -kv[1])
        tot = sum(rounds[-1].values())
        out[k] = {'rounds': rounds, 'top2': [fin[0][0], fin[1][0]], 'margin': 100 * (fin[0][1] - fin[1][1]) / tot}
    out['unassigned'] = sum(1 for h in hds if h is None)
    return out


# --- fixed-maps model family for Alaska (ballots weighted, then ranked-choice tabulation) ----------------------
def contest_ballots(sessions, contest_id):
    bl, hds = [], []
    for s in sessions:
        r = s['r'].get(contest_id)
        if r is not None:
            bl.append(r); hds.append(s['hd'])
    N = collections.Counter(h for b, h in zip(bl, hds) if any(x is not None for x in b))
    return bl, hds, N

def ballot_weights_alpha(hds, N, P, A, model, alpha):
    """Per-ballot weights. M2: district total P+aA shared over its N_d valid ballots (unassigned ballots get the
    state average); M1/M4 are M2 at alpha=0 / land only; M3: 1 + aA/P per ballot (unassigned: 1)."""
    Pt, At = sum(P.values()), sum(A.values())
    Nas = sum(v for k, v in N.items() if k is not None)
    if model == 'M3':
        return np.array([1.0 if h is None else 1 + alpha * A[h] / P[h] for h in hds])
    if model == 'M4':
        return np.array([At / Nas if h is None else A[h] / N[h] for h in hds])
    a = 0.0 if model == 'M1' else alpha
    return np.array([(Pt + a * At) / Nas if h is None else (P[h] + a * A[h]) / N[h] for h in hds])

def signed_rcv_margin(bl, w, lead_cid):
    rounds = tabulate(bl, w)
    fin = sorted(rounds[-1].items(), key=lambda kv: -kv[1])
    m = 100 * (fin[0][1] - fin[1][1]) / sum(rounds[-1].values())
    return m if fin[0][0] == lead_cid else -m

def pairwise_preference(ballot, x, y):
    """Which of x, y the ballot ranks higher, applying the same overvote / two-skip exhaustion rules."""
    skips = 0
    for c in ballot:
        if c is None:
            skips += 1
            if skips >= 2:
                return None
            continue
        skips = 0
        if c == 'OV':
            return None
        if c == x or c == y:
            return c
    return None

def district_unit_signs(bl, hds, lead_cid, other_cid):
    """County-unit analogue: in each state House district, the head-to-head winner between the two statewide
    finalists takes the district's whole weight. Unassigned ballots belong to no unit and are excluded."""
    t = collections.defaultdict(lambda: [0, 0])
    for b, h in zip(bl, hds):
        if h is None:
            continue
        p = pairwise_preference(b, lead_cid, other_cid)
        if p == lead_cid:
            t[h][0] += 1
        elif p == other_cid:
            t[h][1] += 1
    return {h: float(np.sign(v[0] - v[1])) for h, v in t.items()}

def critical_alpha_numeric(f, grid=(0, 0.1, 0.3, 1, 1.8, 3, 5, 10, 30, 100, 300, 1000, 1e4), tol=1e-4):
    """First positive alpha where f changes sign, by grid search then bisection; inf if none on the grid."""
    vals = [(a, f(a)) for a in grid]
    for (a0, f0), (a1, f1) in zip(vals, vals[1:]):
        if f0 == 0 and a0 > 0:
            return a0
        if f0 * f1 < 0:
            lo, hi, flo = a0, a1, f0
            while hi - lo > tol * max(1.0, lo):
                mid = 0.5 * (lo + hi); fm = f(mid)
                if fm * flo > 0:
                    lo, flo = mid, fm
                else:
                    hi = mid
            return 0.5 * (lo + hi)
    return float('inf')
