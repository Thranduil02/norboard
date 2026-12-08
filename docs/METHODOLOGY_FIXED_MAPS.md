# Methodology decision: fixed maps, single winners (8 December 2026)

**Decision (George Parish):** every office keeps its existing boundaries and a single winner. House district maps are
not redrawn and House seats are not reapportioned between states. Land can therefore act only *within* a contest, by
changing how much each local unit's votes count. Norway's own mechanism — apportioning seats between constituencies by
P + 1.8A — has no counterpart under this decision; the models below are analogues and must be described as such.

## Models

For local unit i (county; county part within a House district; Alaska state House district) with population P_i,
land area A_i (km²), valid ballots V_i and votes a_i, b_i for the contest's top two candidates, d_i = (a_i − b_i)/V_i.
Every weighted model is linear-fractional in α: margin(α) = 100 (X + αY)/(Z + αW).

| Code | Role | Unit weight | Unit contributes |
|---|---|---|---|
| M0 | actual | V_i | d_i (reported margin used) |
| M1 | control: residents, no land | P_i | d_i |
| **M2** | **primary: Norwegian analogue** | **P_i + αA_i** | **d_i** |
| M2U | winner-take-all sensitivity (county-unit) | P_i + αA_i | sign(a_i − b_i) |
| M2U0 | baseline for M2U | P_i | sign(a_i − b_i) |
| M3 | sensitivity: keeps turnout | V_i(1 + αA_i/P_i) | d_i |
| M4 | diagnostic: land only | A_i | d_i |

- **Decomposition.** M2 − M0 = (M1 − M0) + (M2 − M1). The first term is the *residents-versus-voters* effect: it is not
  pure turnout, because P counts non-citizens, children and unregistered residents (as Norway's "inhabitants" do).
  Only the second term is the land effect. Dashboards must show both, not only M2 − M0.
- **Critical α** is the first positive α at which M2 (or M2U, M3) changes sign. Because M2 at α = 0 is M1, it measures
  the land needed to overturn the **population-only** winner, which may already differ from the actual winner.
- **County-unit.** At α = 0 it already flips 40 House seats in 2026 because counties split within districts are
  winner-take-all; it measures unit aggregation, not land. Use it for statewide contests only, always reported against
  M2U0, and not for the House.

## The coefficient α

1.8 persons-equivalent per km² is a Norwegian policy figure (Constitution Art. 57), calibrated to Norway's density and
fixed in absolute terms since 2005. Its effect depends on density through the land share of total weight,
λ = αA/(P + αA).

- Norway, 2025 allocation (inhabitants 1.1.2024; area incl. fresh water): P = 5,550,203, A = 323,808 km², λ = 9.50%.
  `norway.apportion` reproduces all 19 official constituency seat numbers; the area factor moves 9 of 169 seats
  relative to population alone.
- United States (2025 county estimates; 2026 Gazetteer land): P = 341,784,857, A = 9,152,136 km², λ(1.8) = 4.60%.
- **US α giving Norway's land share: 3.92.**

**Default α = 3.92** (decision of 8 December 2026; exact value 3.9218, fixed at 3.92 for reproducibility;
`norboard.ALPHA_DEFAULT`). α = 1.8 is kept as the literal Norwegian reference, and for M2 a per-contest α giving land a
9.5% share *within each contest* is a sensitivity (Norway applies one national coefficient). The V10 reproduction
still uses 1.8, as V10 did. Within a contest the land share at α = 1.8 ranges from about 1% (dense districts) to
78% (Alaska at-large).

## Alaska
Ballots are weighted before ranked-choice tabulation (`alaska.ballot_weights_alpha`); M2/M3 critical α are found
numerically. County-unit analogue: in each state House district the head-to-head winner between the statewide
finalists takes the district's weight; ballots without a district are excluded from that model only.

## Not yet implemented
Fresh-water-inclusive area (needs inland water separated from coastal/Great Lakes water); multi-candidate envelope;
uncertainty layer for close contests.
