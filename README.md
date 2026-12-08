# NorBoard — the electoral weight of land

Counterfactual reweighting of US election returns by population and land area, adapting the area factor used to
apportion seats in Norway (1.8 population-equivalents per km²). Existing offices and districts are held fixed and no
change in voting behaviour is assumed.

Status (December 2026): migrated from an earlier ChatGPT project. The 2026 benchmark dashboard (legacy "V10") has been
rebuilt from raw inputs by a tested Python engine; the longitudinal 1990–2026 study is planned, not implemented.

- `AGENTS.md` — working rules (British English, no fabricated data, reproduce before correcting, UK parked).
- `docs/migration/` — handover notes, methodology, research plan, roadmap and legacy validation record.
- `src/norboard/` — engine: `models` (weighting formulas), `geography` (block → county × district intersections),
  `alaska` (weighted ranked-choice reconstruction from the CVR), `build_2026`.
- `scripts/reproduce_2026.py RAW LEGACY_HTML OUT` — rebuilds the 2026 table, diffs every field against V10, writes the
  dashboard HTML. `scripts/verify_manifest.py` checks local data against the checksum manifest.
- `research/` — literature review and historical data coverage audit.
- `data/` — manifests only; raw data are kept outside Git (see `data/README.md`).

Tests: `python -m pytest -q tests`.
