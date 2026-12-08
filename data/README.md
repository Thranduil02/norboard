# Data

Raw inputs are **not** kept in this repository. It is public and no licence audit of the sources has been done
(CallTheMap returns in particular have unknown redistribution terms).

- `manifests/migration_sha256.csv` lists every file of the 8 December 2026 migration package with size and SHA-256.
- Put the package's `data/` tree at `data/` locally (git-ignored) and run `python -I scripts/verify_manifest.py PACKAGE_ROOT`.
- Source URLs are in `docs/migration/DATA_MANIFEST.md` (inherited; not freshly verified).
