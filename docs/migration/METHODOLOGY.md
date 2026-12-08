# Mathematical methodology
For a local unit i, P_i is total resident population, A_i land area in km², V_i valid ballots, v_ic candidate ballots, s_ic=v_ic/V_i. Weighted share S_c=sum(w_i s_ic)/sum(w_i).

|Model|Weight|
|---|---|
|M0 actual|V_i|
|M1 population control|P_i|
|M2 Norwegian-inspired|P_i+alpha A_i|
|M3 ballot weighted|V_i(1+alpha A_i/P_i)|
|M4 land-only diagnostic|A_i|

Default alpha=1.8 persons/km²; verify the Norwegian legal basis independently. Norway actually apportions parliamentary seats, not ballots; the US models are adaptations with existing districts and offices retained. M1 and M4 are proposed extensions, not fully implemented in legacy V10. Compare all candidates when possible; do not silently drop other votes. Specify ties, zero-population and zero-ballot units, missing data and uncontested races explicitly. A swing in the existing interface is a change in signed victory margin, not conventional half-margin swing.

Let P=sum P_i, A=sum A_i, S_P=sum(P_i s_i)/P and S_A=sum(A_i s_i)/A. S(alpha)=(P S_P+alpha A S_A)/(P+alpha A); derivative=PA(S_A-S_P)/(P+alpha A)^2. The total effect separates exactly into S_P-S_actual (population normalisation) and S(1.8)-S_P (land effect). For a candidate pair with margins D_P,D_A, crossing alpha*=-P D_P/(A D_A), only positive finite crossings are relevant; in multicandidate races find the upper envelope of candidate scores. M3 uses actual local turnout. These formulas require fixed geographic coverage and voting preferences and do not generally describe ranked-choice transfers.

House: use election-year county–district intersections, not whole counties; join Census block IDs to the corresponding congressional district assignment file. V9 derived area from 2020 blocks and rescaled population within county/planning region to 2025 estimates. Connecticut uses 2022 planning region crosswalk. Alaska uses 40 state lower-chamber districts, 2024 ACS and 2025 Gazetteer. Reweight ranked ballots before each RCV tabulation, preserve ballot geography, implement actual exhaustion/tie rules; legacy Alaska result remains provisional. Keep statewide races, historical Electoral College, congressional apportionment and within-district weighting distinct. Do not infer changed voting behaviour.
