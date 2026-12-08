"""Rebuild the 2026 V10 benchmark from raw data, compare with the legacy dashboard, and write a new HTML.
Usage: python -I scripts/reproduce_2026.py RAW_DIR LEGACY_HTML OUT_DIR [--use-processed PATH]"""
import sys, os, json, math, argparse, re, hashlib
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
from norboard import build_2026

def legacy_data(html):
    s = open(html, encoding='utf-8').read()
    i = s.index('const data=') + len('const data=')
    data, end = json.JSONDecoder().raw_decode(s, i)
    return s, i, end, data

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('raw'); ap.add_argument('legacy'); ap.add_argument('out'); ap.add_argument('--use-processed')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    recs, flags, akres, _ = build_2026.build(a.raw, a.use_processed)
    s, i, end, old = legacy_data(a.legacy)
    oldk = {(r['office'], r['race']): r for r in old}
    newk = {(r['office'], r['race']): r for r in recs}
    rows = []
    for k in sorted(set(oldk) | set(newk)):
        o, n = oldk.get(k), newk.get(k)
        for f in build_2026.SCHEMA:
            ov, nv = (o or {}).get(f), (n or {}).get(f)
            if isinstance(ov, (int, float)) and isinstance(nv, (int, float)) and not isinstance(ov, bool):
                d = nv - ov
                status = 'exact' if abs(d) <= 1e-9 else ('rounding' if abs(d) <= 0.005 + 1e-12 else 'delta')
            else:
                d = None; status = 'exact' if ov == nv else 'delta'
            rows.append(dict(office=k[0], race=k[1], field=f, legacy=ov, rebuilt=nv, diff=d, status=status))
    import csv
    with open(os.path.join(a.out, 'reproduction_2026.csv'), 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    from collections import Counter
    print('records legacy', len(old), 'rebuilt', len(recs))
    print('field status', Counter(r['status'] for r in rows))
    rec_status = Counter()
    for k in newk:
        st = {r['status'] for r in rows if (r['office'], r['race']) == k}
        rec_status['delta' if 'delta' in st else 'rounding' if 'rounding' in st else 'exact'] += 1
    print('record status', rec_status)
    for r in rows:
        if r['status'] != 'exact':
            print('  ', r['office'], r['race'], r['field'], r['legacy'], '->', r['rebuilt'], r['diff'])
    # order rebuilt records as legacy did, write HTML with identical presentation layer
    pos = {(r['office'], r['race']): j for j, r in enumerate(old)}
    recs.sort(key=lambda r: pos.get((r['office'], r['race']), 10**6))
    html = s[:i] + json.dumps(recs, ensure_ascii=False, separators=(',', ':')) + s[end:]
    html = html.replace('<title>NorBoard | 2026 midterms</title>', '<title>NorBoard | 2026 midterms (rebuilt)</title>')
    out = os.path.join(a.out, 'NorBoard_2026_rebuilt.html')
    open(out, 'w', encoding='utf-8').write(html)
    json.dump(recs, open(os.path.join(a.out, 'races_2026.json'), 'w'), indent=1, ensure_ascii=False)
    json.dump(flags, open(os.path.join(a.out, 'flags_2026.json'), 'w'), indent=1)
    print('wrote', out, hashlib.sha256(html.encode()).hexdigest()[:16])

if __name__ == '__main__':
    main()
