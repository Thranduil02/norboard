# President 1992–2024 and Senate 1990–2024 under the fixed-maps models

Run 8 December 2026: `python -I scripts/run_historical.py OUT` (updated the same day: Missouri President 2004–2024 from
MEDSL, Missouri Senate 2004–2024 excluded, candidate spellings merged; Electoral College results unchanged). Default α = 3.92; 48 contiguous states (Alaska, Hawaii
and DC are not in the county source and keep their certified results). Definitions: `docs/METHODOLOGY_FIXED_MAPS.md`.
Inputs and checksums: `data/manifests/external_sources.csv`.

## Inputs
- **Returns:** Heideman (2026) v1.0.0, county level, candidate rows summed across party lines; the deciding round where
  the source holds one.
- **Population:** Census July 1 resident population of the election year, per county: intercensal 1990s (stch-icen),
  2000s (co-est00int-tot), 2010s (cc-est2020int; Maine from the alldata file because Census refused the agesex
  download), Vintage 2025 for 2020–2024. Connecticut 2020–2024 old-county figures are apportioned from planning regions
  by 2020 block shares (estimate).
- **Land:** 2020 block land area, fixed for all years.
- **County changes:** merged within the state in years when a county-equivalent is missing from returns, population or
  area (Broomfield CO; Clifton Forge, South Boston and Bedford city VA; Yellowstone NP MT); Shannon→Oglala Lakota and
  Dade→Miami-Dade codes unified.
- **Certified electors:** National Archives, every year; the rebuilt pledged Electoral College reproduces the certified
  result in every year except for faithless electors (2004, 2016) and DC's abstaining elector (2000).

## Data checks and exclusions (21 of 1,008 contests)

| Contest | Reason |
|---|---|
| Senate 1990 AR, GA, MS; 2004 ID; 2010 SD; 2014 AL | uncontested (runner-up < 5%) |
| Senate 2016 LA, 2020 GA | decided in a runoff not in the source |
| Senate 2018 DE | source has only write-ins for New Castle County (58% of the state) |
| Senate 2016 NH | source total is 72% of the presidential total on the same ballot, and shows the losing candidate ahead |
| Senate 2002 TX | El Paso County at under half its usual share of the state vote |
| Senate 1992 FL | Marion County at under half its usual share |
| Senate 1992 LA | October open primary; statewide total 47% of the November presidential total |
| Senate MO 2004, 2006, 2010, 2012, 2016, 2018, 2022, 2024 | Kansas City missing from the source (found by the MEDSL county comparison) |

- Completeness test: a county is suspect when its share of the state's votes is under half its median share in other
  contests within four years; a contest is excluded when suspect counties hold over 1% of the state's population.
  Four contests keep small flagged counties (≤0.6% of population), including NY 2016 Senate (Ontario County).
- Georgia's 1992 and 2008 Senate rows are the runoff rounds (totals equal the official runoff results) and are kept.
  Georgia 1996 was won outright under the 45% threshold then in force.
- Florida 2000: the source's county figures (MEDSL) give Gore +202; the certified result was Bush +537. The certified
  winner is used for the actual Electoral College. The models are unaffected in sign: Florida is D +0.70 with residents
  only and D +0.32 at α = 3.92.
- 20 contests have the source's aggregated "all other candidates" row in the top two (e.g. Perot 1992 in ME, UT, ID, MO;
  Lieberman 2006 in CT, who won). It is treated as one candidate and flagged. Before 2016 the source labels Sanders and
  King as Democrats; seat counts follow the source labels.
- Multi-candidate check at α = 3.92: no weighted third candidate overtakes the top two in any kept contest.

## Electoral College (pledged; D–R)

| Year | Actual (certified winners) | Residents, no land | α = 1.8 | **α = 3.92** | Land only | α at which the winner changes from the α = 0 winner |
|---|---|---|---|---|---|---|
| 1992 | 370–168 | 370–168 | 363–175 | **371–167** | 285–253 | — |
| 1996 | 379–159 | 379–159 | 375–163 | **375–163** | 264–274 | 1,889 |
| 2000 | 267–271 | 287–251 | 273–265 | **273–265** | 56–482 | 7.53 |
| 2004 | 252–286 | 252–286 | 245–293 | **245–293** | 41–497 | — |
| 2008 | 365–173 | 350–188 | 350–188 | **350–188** | 195–343 | 43.65 |
| 2012 | 332–206 | 332–206 | 332–206 | **326–212** | 151–387 | 21.27 |
| 2016 | 232–306 | 277–261 | 245–293 | **229–309** | 92–446 | 0.96 |
| 2020 | 306–232 | 306–232 | 273–265 | **263–275** | 110–428 | 3.62 |
| 2024 | 226–312 | 226–312 | 221–317 | **221–317** | 41–497 | — |

- **2000:** counting residents instead of voters moves Florida to Gore and New Mexico to Bush (287–251); land at
  α = 3.92 moves Iowa and Oregon to Bush but not Florida (273–265). Bush wins only above α = 7.53.
- **2016:** residents-only gives Clinton Florida and Michigan (277–261); land returns Michigan to Trump above α = 0.96
  and also moves Colorado, Maine (statewide electors), Minnesota, New Mexico and Nevada. At α = 3.92 Trump 309–229,
  with Florida staying with Clinton (D +0.22).
- **2020:** at α = 3.92 Arizona (critical α 1.04), Georgia (1.57), Nevada (0.74) and Wisconsin (3.62) move to Trump,
  275–263. The presidency changes at α = 3.62, just below the default; at α = 1.8 Biden still wins 273–265.
- 1992, 2004 and 2024 do not change winner at any α.

## Senate (seats won among contests kept)
Land alone (α = 3.92 against residents-only) changes 0–3 seats per cycle; every land-caused change since 1996 goes to
the Republican candidate. Per-cycle tallies are in `historical_summary.json`.

## Trend in the land effect
Mean shift in the Republican-minus-Democratic margin caused by land (M2 at 3.92 minus residents-only), across contests:

| | 1992 | 1996 | 2000 | 2004 | 2008 | 2012 | 2016 | 2020 | 2024 |
|---|---|---|---|---|---|---|---|---|---|
| President | 0.57 | 0.85 | 1.63 | 1.59 | 1.89 | 1.96 | 2.71 | 3.04 | 2.95 |
| Senate | 0.84 | 1.10 | 1.40 | 0.98 | 1.28 | 1.77 | 2.33 | 2.90 | 2.56 |

The land effect has grown about fivefold since 1992 although land's share of the total weight fell (48 states, α = 3.92:
10.6% in 1992, 8.2% in 2024) as population grew. The growth therefore comes from the divergence between how sparse and
dense counties vote, consistent with the urban–rural realignment literature. The residents-versus-voters effect is
smaller and mostly favours Democrats (−0.2 to −0.7 points). These are unweighted means across states; Senate cycles
cover different sets of states.

## Not yet done
Alaska, Hawaii and DC (need sub-state population and area for Alaska's districts; Hawaii county data); governors after
2020; House; uncertainty for close contests; MAUP diagnostic with precinct data.

Upstream data issues found in Heideman v1.0.0 and worth reporting to the maintainer: DE 2018 Senate (New Castle), NH 2016
Senate (statewide undercount), TX 2002 Senate (El Paso), NY 2016 Senate (Ontario), Iowa House 2012/2014 (totals about
double), FL 2000 President (pre-certification figures), Oglala Lakota County coded 46113 in 2024.
