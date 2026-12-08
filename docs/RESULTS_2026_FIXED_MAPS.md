# 2026 results under the fixed-maps model family

Run 8 December 2026: `python -I scripts/run_models_2026.py data/raw dashboard/NorBoard_v10_audit.html out`.
M2 and M3 at α = 1.8 reproduce the rebuilt V10 values to ≤3×10⁻¹⁴. α_eq = 3.92 is the US coefficient that gives land
Norway's 2025 share of total weight (9.5%). Definitions: `docs/METHODOLOGY_FIXED_MAPS.md`.

## Full-chamber totals (holdovers included)

| Model | House D–R (other, unresolved) | Senate D–R | Governors D–R |
|---|---|---|---|
| actual | 260–173 (0, 2) | 56–44 | 30–20 |
| M1 residents only | 260–173 (0, 2) | 55–45 | 31–19 |
| **M2, α = 1.8** | **256–176 (1, 2)** | **54–46** | **29–21** |
| M2, α = 3.92 | 256–176 (1, 2) | 54–46 | 28–22 |
| M2, 9.5% land share per contest | 256–177 (0, 2) | 55–45 | 29–21 |
| M2U0 county-unit, α = 0 | 285–147 (1, 2) | 56–43 + 1 I | 32–18 |
| M2U county-unit, α = 1.8 | 280–152 (1, 2) | 55–45 | 31–19 |
| M3 ballot, α = 1.8 | 254–179 (0, 2) | 55–45 | 29–21 |
| M3 ballot, α = 3.92 | 251–182 (0, 2) | 55–45 | 28–22 |
| M4 land only | 215–217 (1, 2) | 44–56 | 14–36 |

## Which changes are caused by land?

Every contest whose winner differs between actual, M1 and M2 (margins in percentage points, leader minus runner-up;
negative = runner-up ahead):

| Contest | Actual | M1 | M2 (1.8) | M2 (3.92) | Critical α (M2) | Cause |
|---|---:|---:|---:|---:|---:|---|
| AK-AL | R +2.69 | R +1.00 | I +3.82 | I +4.47 | 0.10 | land |
| MT-01 | D +3.84 | D +3.75 | R +1.29 | R +4.78 | 1.24 | land |
| NV-02 | D +5.86 | D +5.06 | R +5.53 | R +12.40 | 0.72 | land |
| SEN-KS | D +5.06 | D +4.28 | R +0.55 | R +5.00 | 1.57 | land |
| GOV-KS | D +0.70 | D +0.03 | R +4.82 | R +9.29 | 0.01 | land (M1 almost tied) |
| GOV-NV | D +7.73 | D +8.89 | D +2.13 | R +3.80 | 2.49 | land, only at α = 3.92 |
| AZ-02 | R +1.05 | D +0.87 | D +5.01 | D +7.89 | — | residents, reinforced by land |
| CO-04 | D +0.91 | R +0.35 | R +6.75 | R +12.08 | — | residents, reinforced by land |
| MN-01 | D +0.10 | R +0.02 | R +0.86 | R +1.71 | — | residents, reinforced by land |
| NC-03 | D +0.11 | R +1.81 | R +1.92 | R +2.03 | — | residents |
| NC-05 | D +0.12 | R +1.48 | R +2.12 | R +2.83 | — | residents |
| FL-04 | R +2.09 | D +2.33 | D +2.12 | D +1.89 | 22.85 | residents; land works against |
| SEN-MS | D +0.82 | R +0.65 | R +0.50 | R +0.34 | 10.25 | residents; land works against |
| TN-05 | R +4.94 | D +1.16 | R +0.20 | R +1.68 | 1.52 | residents flip it; land flips it back |
| TN-09 | R +1.13 | D +1.33 | R +0.15 | R +1.77 | 1.61 | residents flip it; land flips it back |
| GOV-FL | R +1.27 | D +0.15 | R +0.07 | R +0.33 | 1.21 | residents flip it; land flips it back |

- V10's nine House flips at α = 1.8 split into **3 caused by land** (AK-AL, MT-01, NV-02) and **6 caused by counting
  residents instead of voters** (AZ-02, CO-04, FL-04, MN-01, NC-03, NC-05). Land also reverses two residents-only flips
  (TN-05, TN-09). Senate: land causes SEN-KS; SEN-MS is a residents effect. Governors: land causes GOV-KS and reverses
  GOV-FL.
- Median absolute effect (percentage points): House land 0.09, residents 0.43; Senate land 0.95, residents 0.90;
  governors land 0.61, residents 0.72. Inside House districts the land term is small because land varies little
  within most districts.
- 78 contests have a finite critical α. The lowest are GOV-KS (0.01), AK-AL (0.10), NV-02 (0.72), GOV-FL (1.21), MT-01
  (1.24), TN-05 (1.52), SEN-KS (1.57), TN-09 (1.61), GOV-NV (2.49), NC-14 (3.96), TX-23 (4.00), SEN-ME (4.22).
- County-unit results are dominated by winner-take-all aggregation (40 House flips already at α = 0), so they say
  little about land.

Race-level outputs (`models_2026.csv`) are not committed: they derive from CallTheMap data whose terms are unknown.
