# Pipeline (run order)

All scripts run with `python -I`; inputs are under `data/raw` and `data/external` (checksums in
`data/manifests/external_sources.csv`); WORK is any output directory (we use `/home/claude/work`).

1. `scripts/run_models_2026.py data/raw dashboard/NorBoard_v10_audit.html WORK/out_models` — 2026 contests.
2. `scripts/run_historical.py WORK/hist` — President 1992–2024 and Senate 1990–2024 (Heideman; Missouri from MEDSL).
3. `scripts/analyse_time_trend.py WORK/hist WORK/trend` — decomposition and trends, 1990–2024.
4. `scripts/crosscheck_medsl.py WORK` — county-level check against MEDSL 2000–2024.
5. `scripts/run_long_series.py WORK/hist WORK/long` — President 1900–2020 (Algara–Amlani) and its Electoral College.
6. `scripts/run_long_offices.py WORK/hist WORK/long` — Senate 1914–2020 and governors 1900–2020.
7. `scripts/run_apportionment.py WORK/app` — House apportionment on P + αA, 1910–2020, and electors 1912–2024.
8. `scripts/analyse_all_offices.py WORK` — combined series, breaks, flips (about four minutes: bootstrap).
9. `scripts/make_paper_figures.py WORK paper/figures`, `scripts/make_paper_tables.py WORK paper/tables`,
   `scripts/make_report_assets.py WORK report` — figures and tables.
10. `latexmk -pdf` in `paper/` (the paper) and `report/` (the full analysis).
