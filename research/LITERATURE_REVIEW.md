# Literature review — the electoral weight of land

Status: first pass, 8 December 2026. Built from targeted web searches and primary pages (Storting, regjeringen.no,
Census, Dataverse/Zenodo records, publishers). It is **not** a systematic database search: Web of Science, Scopus,
Google Scholar, SSRN and Norwegian-language book literature have not been searched. Every reference below was checked
against a retrieved page; the "Checked" column says what was seen. Nothing here is cited from memory alone.

## 1. What Norway actually does — and what NorBoard is not

- **Rule.** Seats in the Storting are apportioned *between 19 multi-member constituencies* on a distribution figure of
  1 point per inhabitant plus 1.8 points per km² (Constitution Art. 57). Each constituency gets at least four seats.
  150 seats are allocated this way and 19 levelling seats (one per constituency) are allocated nationally.
- **Divisors.** The seat-to-constituency apportionment uses pure odd divisors 1, 3, 5, 7, … on the distribution figure
  (2012 allocation document; old Election Act §11-3). The *modified* Sainte-Laguë (first divisor 1.4) applies to the
  allocation of seats between **parties**, not between constituencies. The two should not be conflated (UK_PARKED.md
  mixes them).
- **Timing.** A 2022 constitutional amendment made the apportionment recalculated before each election; previously it
  was every eight years. The current form dates from the 2003 reform, first used in 2005.
- **Area definition.** Kartverket measures constituency area as mainland with islands, **including fresh water**,
  excluding territorial waters. NorBoard uses Census `ALAND`, which excludes inland water. This is a definitional
  mismatch that should be stated and tested.
- **Reform debate.** The Election Act Commission (NOU 2020:6) reviewed the system; at least one consultation response
  states that a commission majority proposed removing the area surcharge. The 1.8 factor was nevertheless retained,
  and Norway's area factor continued to apply in 2025. *Primary text of the commission's majority position not yet
  retrieved — confirm from NOU 2020:6 itself before citing.*
- **Effect in Norway.** A 2026 West European Politics election report states that since 2005 the weighted formula has
  moved nine seats from peripheral to central areas, i.e. the fixed 1.8 coefficient erodes as population grows.
  Aardal (2011; 2022) gives the standard account of the system and its "people and territory" rationale.

**Consequence for NorBoard.** Norway weights *seats between districts*; nobody weights individual ballots within a
single-winner contest. NorBoard's M2/M3 are therefore analogues, not simulations. The closest faithful analogue is
experiment E (inter-district apportionment). The within-contest models should be described as "giving each local
unit's voters a collective weight proportional to P_i + αA_i", which is mathematically a malapportionment of the
electorate inside the contest.

### Comparator: Denmark
Denmark's Folketing apportions constituency seats between regions and multi-member constituencies on population **plus
electorate at the last election plus 20 × area in km²**, by largest remainders. Denmark therefore (a) uses a much
larger per-km² coefficient and (b) mixes in turnout-like information (the electorate). Both are relevant to the α
sensitivity range and to M3 (ballot weighting), which also carries turnout information.

### Comparator: international standards
The Venice Commission's Code of Good Practice requires seats to be distributed evenly between constituencies on
population-type criteria; geographical criteria may be taken into account, but deviations should not exceed 10% and
certainly not 15% except in special circumstances (e.g. sparsely populated administrative units).

## 2. The coefficient does not transfer one-to-one

α has units of persons per km², so the same number means different things in countries of different density. A
dimensionless invariant is the **land share of total weight**, λ = αA / (P + αA).

| | P | A (km²) | ρ = P/A | λ at α = 1.8 |
|---|---:|---:|---:|---:|
| Norway, 2025 allocation (inhabitants 1.1.2024) | 5,550,203 | 323,808 (incl. fresh water) | 17.1 | 9.5% |
| Norway, 2012 allocation basis | 4,985,870 | 323,785 (incl. fresh water) | 15.4 | 10.5% |
| United States, 2025 est. / 2026 Gazetteer land | 341,784,857 | 9,152,136 | 37.3 | 4.6% |

Matching Norway's current λ (equivalently α/ρ) in the US requires **α ≈ 3.92**, not 1.8 (the 2012 figures give 4.4;
Norway's λ falls as its population grows, because 1.8 is fixed). Using 1.8 in the US gives land under half its
relative weight in Norway. Recommendation: report against λ as the primary axis, with α = 1.8 and α = 3.92 as the two
named reference points, and test fresh water included on the US side as a sensitivity. Applying 1, 3, 5, … divisors to
the 2025 figures reproduces all 19 official constituency seat numbers (`norway.apportion`).

## 3. Malapportionment

- Samuels & Snyder (2001) define a malapportionment index MAL = ½ Σ|s_i − v_i| and compare 78 countries; single-member
  districts go with higher lower-chamber malapportionment, federalism and size with upper-chamber malapportionment.
  **Use:** report MAL for every NorBoard weighting (with s_i the weight share and v_i the population share), so the
  counterfactuals are placed on a known comparative scale.
- Lee & Oppenheimer (1999) on the consequences of equal state representation in the Senate; Ansolabehere & Snyder
  (2008) on the one-person-one-vote revolution in the US; Ladewig & Jasinski (2008) on *interstate* House
  malapportionment arising from fixed House size and whole-seat apportionment. These frame the actual US baseline:
  NorBoard's "actual" is already malapportioned between states (Senate, Electoral College, House rounding).
- Kennedy-Shaffer (2025, arXiv) measures demographic over-/under-weighting in the House, Senate and Electoral College
  from 2000–2020 Census data and explicitly avoids counterfactual outcomes — the nearest recent quantitative work,
  complementary rather than overlapping.

## 4. The US urban–rural realignment

- Rodden (2019) traces the alignment of party with density from the industrial era and its consequences under
  single-member districts. Chen & Rodden (2013) show by districting simulation that Democratic geographic
  concentration produces electoral bias without intent ("unintentional gerrymandering").
- Gimpel, Lovin, Moy & Reeves (2020) find urban–rural partisan differences persist after individual-level controls,
  with both density and distance from cities associated with partisanship.
- Scala & Johnson (2017) document a continuum of presidential voting across the rural–urban gradient, 2000–2016,
  rather than a dichotomy. Nemerever & Rogers (2021) show that results can depend on how rurality is measured.

**Implication.** The land effect S(α) − S_P has the sign of S_A − S_P, i.e. of the covariance between land share and
candidate share. If the literature's divergence is right, |S_A − S_P| should have grown over 1990–2026; that is a
testable prediction for experiment B, not an assumption.

## 5. Areal units and spatial statistics

- Openshaw (1984) and Fotheringham & Wong (1991) establish that aggregate statistics depend on the scale and zoning of
  areal units (MAUP), unpredictably so in multivariate analysis.
- **Specific to NorBoard:** county-level weighting assigns a county's average vote share to all of its land. The
  difference between precinct- and county-level land weighting is Σ_i (A_i/A)(S_A,i − s̄_i), the area-weighted
  within-county covariance of land and preference. If rural precincts within counties lean the same way as rural
  counties, county aggregation **attenuates** the land effect. This can be measured directly for 2016–2024 with
  precinct shapefiles (VEST, MEDSL) and should be reported as a MAUP diagnostic (experiment G).

## 6. Counterfactual methods

- Gelman & King (1994) provide the standard framework for hypothetical elections with uncertainty (seats–votes,
  bias, responsiveness). Geruso, Spears & Talesara (2022) model Electoral College inversions from state-level
  presidential data back to 1836.
- NorBoard's reweighting is a deterministic accounting identity given the returns. Claims of the form "this seat
  would have flipped" in close races need a separate uncertainty layer (count revisions, missing local returns,
  population-estimate error), not significance tests on the identity itself. This matches the research plan's
  distinction between deterministic counterfactuals and sampling uncertainty.

## 7. Novelty

Searches combining Norwegian area factor / population-plus-area weighting / land-weighted votes with US elections
found visualisation commentary ("land doesn't vote") and malapportionment measurement, but **no study applying a
population-plus-area weighting to US election returns**. This is weak evidence: a systematic search (terms below) in
Google Scholar, Web of Science, SSRN, arXiv and Norwegian/Danish sources is still needed before any novelty claim.

Suggested terms: "area factor" apportionment; "arealfaktor"; "territorial representation" weighting; "land-weighted"
vote; "population and area" apportionment counterfactual; "malapportionment" counterfactual election United States;
"density" "electoral weight".

## 8. Recommended changes to the methodology

1. Describe M2/M3 as within-contest analogues; make experiment E (apportionment between districts, à la Norway) a
   first-class model, not a side experiment.
2. Use λ (or α/ρ) as the headline sensitivity axis; report α = 1.8 and the Norway-equivalent α = 3.92.
3. Add a fresh-water-inclusive area variant (Norway's definition), using inland water only.
4. Report the Samuels–Snyder MAL index for each weighting and year.
5. Report a county-versus-precinct MAUP diagnostic where precinct data exist (2016–2024).
6. Keep Denmark's formula (population + electorate + 20 × area) as a second real-world comparator.
7. Correct UK_PARKED.md: pure odd divisors for district apportionment; modified Sainte-Laguë only for parties.

## References

| Reference | Checked |
|---|---|
| Norwegian Constitution Art. 57 (as amended 2022): 1 point/inhabitant, 1.8/km², ≥4 seats per constituency, reallocation every four years. Text via Innst. 411 S (2021–2022), stortinget.no; English text via te.gob.mx (ACE/TEPJF) | proposal text and English translation seen; Lovdata blocked automated access |
| Kommunal- og distriktsdepartementet (2024), *Fordeling av mandatene for stortingsvalget i 2025*, regjeringen.no | search snippet: 2022 amendment, recalculation each election |
| Kartverket / KMD (2020), *Valgdistriktenes areal – 2021*, regjeringen.no PDF | definition incl. fresh water seen |
| KRD (2012), *Fylkesfordeling av stortingsmandater 2013–2017*, regjeringen.no PDF | totals 323,785 km², 4,985,870; divisors 1,3,5,… seen |
| KDD (2024), *Mandatfordeling 2024, med virkning for stortingsvalget i 2025*, regjeringen.no PDF | full 19-row table seen; totals computed here |
| NOU 2020:6 *Frie og hemmelige valg – Ny valglov* | record seen; area-factor majority position only via a consultation response (V. Sætre) — **unverified** |
| The 2025 Norwegian election, *West European Politics* (2026), doi:10.1080/01402382.2026.2646662 | search snippet only; authors not retrieved |
| Aardal, B. (2011) The Norwegian electoral system and its political consequences, *World Political Science* 7(1) | abstract seen |
| Aardal, B. (2022) Representation on a mixed basis — people and territory: the Norwegian solution | repository record seen; venue not confirmed |
| Denmark, Folketing (Parliamentary) Elections Act, Consolidated Act No. 4 of 8 January 2024, s. 10 | International IDEA extract seen |
| Venice Commission (2002) *Code of Good Practice in Electoral Matters* (document number not yet confirmed) | 10%/15% deviation guidance seen in Venice Commission report extracts |
| Samuels, D. & Snyder, R. (2001) The value of a vote, *BJPolS* 31(4):651–671 | abstract seen |
| Lee, F. E. & Oppenheimer, B. I. (1999) *Sizing Up the Senate*. University of Chicago Press | publisher page seen |
| Ansolabehere, S. & Snyder, J. M. (2008) *The End of Inequality*. W. W. Norton | publisher/author pages seen |
| Ladewig, J. W. & Jasinski, M. P. (2008) On the causes and consequences of and remedies for interstate malapportionment of the U.S. House, *Perspectives on Politics* 6(1):89–107 | abstract seen |
| Kennedy-Shaffer, L. (2025) One person, how many votes? Demographic distortions in United States elections, arXiv:2509.19500 | full text page seen |
| Rodden, J. A. (2019) *Why Cities Lose*. Basic Books | publisher page seen |
| Chen, J. & Rodden, J. (2013) Unintentional gerrymandering, *QJPS* 8(3):239–269, doi:10.1561/100.00012033 | paper seen |
| Gimpel, J. G., Lovin, N., Moy, B. & Reeves, A. (2020) The urban–rural gulf in American political behavior, *Political Behavior* 42:1343–1368, doi:10.1007/s11109-020-09601-w | paper seen |
| Scala, D. J. & Johnson, K. M. (2017) Political polarization along the rural-urban continuum?, *Annals AAPSS* 672(1):162–184, doi:10.1177/0002716217712696 | abstract seen |
| Nemerever, Z. & Rogers, M. (2021) Measuring the rural continuum in political science, *Political Analysis* 29(3):267–286 | abstract seen |
| Openshaw, S. (1984) *The Modifiable Areal Unit Problem*, CATMOG 38. Geo Books | catalogue records seen |
| Fotheringham, A. S. & Wong, D. W. S. (1991) The modifiable areal unit problem in multivariate statistical analysis, *Environment and Planning A* 23:1025–1044 | abstract seen |
| Gelman, A. & King, G. (1994) A unified method of evaluating electoral systems and redistricting plans, *AJPS* 38(2):514–554 | author page seen |
| Geruso, M., Spears, D. & Talesara, I. (2022) Inversions in US presidential elections: 1836–2016, *AEJ: Applied* 14(1):327–357 | RePEc record seen |
