# Historical dataset coverage audit (US, 1990–2026)

Status: 8 December 2026. "Verified" means the files themselves were downloaded and checked here; "record" means only
the catalogue/landing page was read. Dataverse, Zenodo and census.gov downloads are blocked from this workspace's shell
(egress allowlist); GitHub release assets are reachable.

## 1. Bottom line

- **President, Senate and House 1990–2024 at county level (48 contiguous states) are covered by one open dataset**:
  Heideman (2026) v1.0.0, CC BY 4.0. Files verified against its SHA-256 list. This removes the main obstacle to the
  longitudinal study, including the hardest part (county × district House returns).
- **Gaps that need other sources:** governors after 2020; all Senate *special* elections; Alaska, Hawaii and DC
  (excluded from the Heideman release); candidate detail before 2000 (President) and 2016 (Senate), where minor candidates are
  aggregated; ranked-choice rounds (Maine 2018+, Alaska 2022+).
- **Geography is the harder problem**, not returns: election-year district boundaries for 1992–2010, consistent county
  definitions (Connecticut 2022, Virginia cities, Alaska), and a time-consistent land-area basis.
- 1990–2024 at county level is feasible for President/Senate now and for the House with known gaps. Extending before
  1990 relies on Algara & Amlani (President/Senate/Governor to 1872) and ICPSR historical files.

## 2. Election returns

| Source | Offices / years | Geography | Licence | Status |
|---|---|---|---|---|
| Heideman (2026) *US county-level election results*, v1.0.0, doi:10.5281/zenodo.22976553 | House 1990–2024; Senate 1990–2024 (regular only); President 1992–2024 | county; county × district for House | CC BY 4.0 compilation; upstream state terms vary | **verified** (summary, gaps, sources, dictionary; checksums OK) |
| MIT MEDSL *County Presidential Election Returns 2000–2024*, doi:10.7910/DVN/VOQCHQ | President 2000–2024 | county | CC0 (per Heideman's licence audit) | record |
| MEDSL *U.S. House 1976–2024* | House | district totals only | CC0 (per Heideman) | record |
| MEDSL precinct returns (2016–2024, incl. *2024 Precinct-Level Returns*) | all offices on ballot | precinct | CC0 (per Heideman) | record |
| Algara & Amlani (2021) replication data, doi:10.7910/DVN/DGUMFI | President, Senate, Governor 1872–2020 (governor file named 1865–2020) | county | CC0 (per Heideman) | record; file names from secondary page |
| VEST precinct shapefiles (2016 onwards), Harvard Dataverse | general-election offices | precinct polygons | see Dataverse | record |
| ICPSR 1 / 13 / 8611 historical returns | 1824–1990 | county | ICPSR terms | record |
| Dave Leip's Atlas | President 1912–2024; Senate, House, Governor (various) | county, CD, New England towns | **licensed** (institutional) | record |
| CallTheMap 2026 (in hand) | 2026 House, Senate, Governor, statewide | county / county part | open access (user, 8 Dec 2026); licence text to record | in hand |

### Heideman v1.0.0 — what the files show
- County rows per year: President 3,107–3,109; House 2,769 (1990) to 3,107; Senate 1,873–2,288 (32 contiguous states
  each cycle, as expected from the three Senate classes minus Alaska/Hawaii).
- `gaps.csv`: 41 state-year-office rows not fully covered. House: 25 partial, 6 none (MI 1996, MS 1996, OH 1998,
  PA 1990, PA 1992, TX 1990). Senate: 8 states with only a special election that year (excluded), 2 partial
  (AR 1990, ID 2022). President: none.
- House partial coverage is mostly unopposed winners not printed on the ballot (FL, LA, OK) or not tabulated (AR);
  84 such seats are listed in `no_ballot.csv`. These are true zeros of information: NorBoard must treat them as
  uncontested, never impute a margin.
- `quality_flag`: 50,069 county rows carry `other_candidates_aggregated` (President before 2000, Senate before 2016),
  so the multi-candidate envelope cannot be computed for those years; 6,851 `one_party_race`.
- `SOURCES.csv` has 1,870 rows (1,523 distinct source tokens; a token can serve several offices): 1,213 rows
  `cc0_verified`; 60 `state_restrictive` (FL, IN, CO, WI) and 22 `state_conditional` (NC, UT). Publishing derived rows
  from those states needs a terms check.

### Coding issues found
- **Connecticut** is coded with the eight pre-2022 counties (09001…09015) in every year, including 2024. Census Vintage
  2025 population uses the nine planning regions. Joining needs old-county population for 2022+ (NHGIS crosswalk) or
  a block-level re-aggregation.
- **Oglala Lakota County, SD** appears as 46102 in 2016 and 2020 but as the retired code 46113 (Shannon) in 2024
  presidential data. Must be recoded before joining to population.
- Broomfield, CO (08014) appears from 2004 and Bedford city, VA (51515) until 2012, consistent with the Census list of
  county changes. Clifton Forge, VA (51560) appears only in 1992 and 1996, although it remained a county-equivalent
  until July 2001 — check how its 2000 votes were assigned. Population and area series must follow the same
  election-year inventory.

## 3. Population

| Need | Source | Status |
|---|---|---|
| County population each election year | Census county intercensal totals 1990–2000, 2000–2010, 2010–2020; Vintage 2025 for 2020–2025 (in hand) | record (Census dataset pages) |
| 2026 | Vintage 2026 not yet released; V10 used July 2025 for a November 2026 election | flag as a documented approximation |
| Sub-county (House intersections) | 1990/2000/2010/2020 block counts; NHGIS block-to-block crosswalks (1990→2010, 2000→2010, 2010↔2020) | record |
| Connecticut 2022 change | NHGIS crosswalks for non-census years incl. 2022 CT counties (released Dec 2025) | record |

## 4. Land area

- Gazetteer/TIGER land area changes between vintages for cartographic reasons (V10 found 0.11% between 2020 blocks and
  the 2026 Gazetteer). For a time series, **use one fixed area basis** (2020 block `ALAND20`, aggregated to each
  year's counties via NHGIS crosswalks) so that changes in weight reflect boundary changes, not survey revisions.
- Norway's definition includes fresh water; add an inland-water variant (Census `AWATER` mixes inland, coastal and
  Great Lakes water, so inland water must be separated).

## 5. Congressional district boundaries

| Period | Source | Status |
|---|---|---|
| 103rd–114th Congresses (1993–2016) | Lewis, DeVine, Pitcher & Martis (2013) shapefiles, UCLA (TIGER-based from the 103rd) | record |
| 110th, 113th–120th | Census block equivalency files (2000 / 2010 / 2020 blocks) | record |
| 106th–109th; 1990s block-level plans | not yet located | **open** |
| Mid-decade plans | Census pages list: 115th (FL, MN, NC, VA for 2016), 116th (CO, MN, PA), 119th (AL, GA, LA, NY, NC), 120th (AL, CA, FL, LA, NC, OH, TN, TX, UT) | record; 1990s/2000s changes (e.g. Texas 2004) still to compile |

Heideman's House rows already carry the district for each county part, so returns are split by district; what is
missing is the population and area of each county × district part for each plan. Lewis et al. polygons overlaid on
blocks of the matching census give this for 1992–2010.

### Risk found in the 2026 benchmark
The Census 120th-Congress page says the **national block equivalency file was regenerated on 7 October 2026** so that
Missouri uses its 2022/2024 plan in 2026. The `NationalCD120.txt` in our migration package is dated **5 October 2026**.
Its Missouri county-to-district sets match CallTheMap's 2026 county returns for all eight districts, which suggests
the plan is right, but block-level identity has not been checked. **Action:** download the current national 120th BEF
(or the 118th Missouri file) and diff Missouri assignments; re-run the reproduction if they differ.

## 6. Special cases to handle explicitly

Alaska (no counties; state-house districts change each decade; RCV from 2022); Hawaii (not in the Heideman release);
DC (President only); Maine RCV (2018+); Georgia and Louisiana runoffs; Senate specials; Nebraska and
Maine split electoral votes; Virginia independent cities; New England towns (finer units available from Leip).

## 7. Feasibility by experiment

| Experiment | 1990–2024 | Blocking items |
|---|---|---|
| A President | yes (1992–2024 Heideman; 2000–2024 MEDSL cross-check) | AK/HI/DC from MEDSL/Algara; minor candidates pre-2000 |
| A Senate | yes for regular races | specials; AK/HI |
| A Governors | to 2020 (Algara & Amlani) | 2021–2026 sources |
| A House | yes with listed gaps | county × district population/area per plan (1992–2010 hardest) |
| B, C, F | follow A | none extra |
| D (fixed vs contemporaneous population) | yes | NHGIS-harmonised county series |
| E (inter-district apportionment) | yes | none extra |
| G MAUP | 2016–2024 only (precinct data) | precinct shapefiles download |

## 8. Where to keep the data

Keep raw data out of Git (repo is public). Recommended: a **private Zenodo or OSF project** (or Git LFS in a separate
private repository) holding the raw files exactly as downloaded, with `data/manifests/*.csv` in this repo recording
URL, access date, SHA-256 and licence, plus a fetch script for sources that allow automated download. Publish only
derived results whose upstream terms permit it (check CallTheMap, and the FL/IN/CO/WI/NC/UT state terms).

## Update, 8 December 2026: sources used for the historical series

- **Algara & Amlani (2021), doi:10.7910/DVN/DGUMFI** — CC0 confirmed on the Dataverse record; county presidential
  returns 1868–2020 and the authors' state-level file (`1868_2020_presvote.dta`, md5 matches Dataverse). Used for the
  1932–2020 presidential series with two-party margins. Defects found: St. Louis County, MO, total is exactly twice its
  two-party vote 1932–2016; Sussex County, DE, 1952 Democratic vote about a ninth of neighbouring years; county returns
  disagree with the state result by more than one point in 20 state-years 1932–2020 (NY minor-party lines, AL 1948,
  1964, 1968, SC 1952 and others), all excluded; 1960 unpledged AL/MS electors recorded as Democratic (corrected).
- **Census decennial county counts 1900–1990 (Forstall 1995)** — the census.gov `cencounts` files, fetched from the
  University of North Texas End-of-Term web archive (the live census.gov and NBER copies were unreachable). US
  government work.
- **MEDSL county presidential returns 2000–2024** (doi:10.7910/DVN/VOQCHQ, v20, CC0) — downloaded by the user through
  the Dataverse guestbook. Used as an independent county-level check (`scripts/crosscheck_medsl.py`). It found that
  Kansas City, MO, is missing from Heideman from 2004 (President and Senate; House from 2000). Missouri's presidential
  returns 2004–2024 now come from MEDSL and Missouri Senate 2004–2024 is excluded; afterwards all 336 state-years agree
  (mean |ΔG| 0.003 points). MEDSL quirks handled: 2024 'TOTAL VOTES CAST', undervote and overvote rows; Kansas City
  coded 2938000 or 36000.
- **Heideman candidate spellings** — some candidates are spelled differently by county (Kansas 2016 Senate: 'Moran,
  Jerry' and 'Jerry Moran'); spellings are now merged within a contest.
- **Heideman (2026) v1.0.0** — defects reported in `docs/RESULTS_HISTORICAL_PRES_SENATE.md`.
