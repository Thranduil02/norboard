"""Verify a local copy of the migration package against data/manifests/migration_sha256.csv.
Usage: python -I scripts/verify_manifest.py PACKAGE_ROOT"""
import csv, hashlib, os, sys
root = sys.argv[1]
man = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'manifests', 'migration_sha256.csv')
bad = 0
for r in csv.DictReader(open(man)):
    p = os.path.join(root, r['path'])
    if not os.path.exists(p):
        print('MISSING', r['path']); bad += 1; continue
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    if h.hexdigest() != r['sha256'] or os.path.getsize(p) != int(r['bytes']):
        print('MISMATCH', r['path']); bad += 1
print('problems:', bad); sys.exit(1 if bad else 0)
