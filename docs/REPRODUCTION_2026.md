# Reproduction of the 2026 benchmark (legacy V10)

Run 8 December 2026: `python -I scripts/reproduce_2026.py data/raw dashboard/NorBoard_v10_audit.html out`.

| Result | Count |
|---|---:|
| Races in V10 / rebuilt | 506 / 506 |
| Exact on every field (≤1e-9) | 502 |
| Within display rounding (≤0.005 pp) | 2 (AK-AL, SEN-AK) + GOV-WY at 3e-6 pp |
| Larger delta | 1 (GOV-AK Norwegian margin, −0.050 pp) |
| Winner changes vs V10 | 0 |

Headline seat totals (actual / Norwegian / ballot weighting) match V10: House D260 R173 unresolved 2 /
D256 R176 IND1 / D254 R179; Senate 56–44 / 54–46 / 55–45; governors 30–20 / 29–21 / 29–21.

Raw → processed: county × district intersections rebuilt from 8,132,968 Census blocks reproduce
`county_district_intersections_v9.csv` (3,778 rows) to ≤1.2e-10. V10 used the `_v9` file; the un-suffixed file uses
2020 Connecticut counties and does not reproduce CT-01…05. 65 CT blocks absent from the 2022 crosswalk carry zero
population and zero land.

## Legacy conventions recovered (not documented in V10)
- Actual margin = difference of the source's rounded `share_pct` values (not recomputed from votes).
- Top two candidates by statewide/district votes; other votes remain in each unit's denominator.
- Statewide races use whole counties/parishes/CT planning regions; House races use county parts with block-based
  intersections; units with zero votes are excluded and not counted.
- One-unit race whose runner-up is absent locally (AZ-03): model margins set to actual (exact for one unit).
- Unopposed: 100 in all models. Not-final races (LA-05, LA-06): model margins null.
- GOV-WY: runner-up (Bextel) absent from CallTheMap county file; county totals from the official WY SoS
  precinct-by-precinct workbook, denominator = all candidate votes incl. write-ins.
- Alaska: see `src/norboard/alaska.py`. Accepted residual deltas (user decision, 8 December 2026):
  AK-AL +0.0009 / −0.0017 / +0.0004; SEN-AK Norwegian +0.0062; GOV-AK Norwegian −0.0498 pp.

## Open issues found
- Alaska CVR first preferences (US House: 287,988) exceed CallTheMap's total (286,579); not reconciled with certified rounds.
- RCV elimination ties are broken arbitrarily, not by lot as Alaska law requires (no tie occurred in 2026).
- Maps, layout and holdover affiliations are reused from V10, not regenerated.
