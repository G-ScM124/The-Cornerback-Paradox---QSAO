# Broader-route measurement: interim results

December 6, 2026. These are revised **2022 weeks 1–9** results, not an independent
season replication. Reference choices were recorded in the
[initial specification](route_benchmark_specification.md) before these INT results.
The [source audit](bdb2026_compatibility_audit.md) describes the separate larger
2023 download and its unresolved attribution requirements.

## Reference diagnostics

The new reference uses 18,215 measured, route-identified C/I assignments from 186
CBs across 136 games. It conditions on the assigned receiver's route and own depth,
scheme, and other-CB receiver context. It does not use targeted status or INT/PD
credit as predictors. All focal-CB observations are excluded from both stages.

The full-window fit has 17 design columns, zero unsupported context rows and zero
negative reference predictions. In 217 observations there is no other-CB
receiver-by-scheme evidence: their receiver correction is zero, while the
contextual reference remains available. Passing these checks establishes
computability, not validity as a measure of latent coverage ability.

## Period consistency on a controlled cohort

Both periods are fitted independently. Within a period, the targeted-only and
broader CB scores share the same new reference. The fixed comparison comprises
68 original pilot CBs with at least ten usable targeted measurements in each
period. The difference is which recorded assignments are averaged into each score.

| Measurements averaged into CB score | CBs | Pearson early–late | Spearman early–late |
|---|---:|---:|---:|
| Targeted only | 68 | 0.106761 | 0.121770 |
| Broader recorded assignments | 68 | 0.463299 | 0.435737 |

The broader score has substantially greater observed consistency, a Pearson
difference of approximately 0.356538. This is encouraging evidence about the
measurement. Broader scores also average more observations, so this does not
separate reduced selection from reduced sampling noise. It does not establish
that the broader score is a complete CB-ability measure. The completed paired
bootstrap below provides uncertainty around this observed improvement.

## Interception comparisons on the original 94-CB cohort

For outcome comparisons, the cohort returns to the original 94 CBs, held fixed to
maintain comparability with the pilot. Both score definitions use the same new
full-window reference. Their outcome is actual CB INT credit per 100 recorded
primary-or-secondary targets: the same 3,652 assignments and 49 INT credits.

| Measurements averaged into CB score | CBs | Pearson with INT rate | Spearman with INT rate |
|---|---:|---:|---:|
| Targeted only | 94 | −0.051313 | −0.037015 |
| Broader recorded assignments | 94 | −0.047235 | −0.032843 |

Both observed associations are weak and near zero. Thus, within this historical
sample, broadening the coverage observations improved observed consistency
without producing a clear point-estimate association with interception rate.
This makes the descriptive finding less dependent on the original targeted-only
average. It does not prove equivalence of the associations, rule out meaningful
relationships, identify bad throws as the mechanism, or demonstrate independence
from true coverage ability.

## Revised paired uncertainty

The pilot's bands are not valid intervals for these revised statistics. The
completed paired bootstrap in `scripts/coverage_route_uncertainty.py` refits the
full-window and both period references with positive game weights, retaining the
94-CB outcome cohort and 68-CB period cohort. Targeted-only and broader scores
use the same reference and weights within each window. Period weights normalize
to each period's observed game count to preserve the scale of the fixed receiver
pooling weight. The output bands are for Pearson correlations and paired
differences, conditional on observed support and model choices. All 1,000 draws
were valid, with the predefined seed 42 and receiver pooling weight 10.

| Pearson statistic | Estimate | Lower 95% credible bound | Upper 95% credible bound |
|---|---:|---:|---:|
| INT correlation: targeted-only score | −0.051313 | −0.165282 | 0.181686 |
| INT correlation: broader-assignment score | −0.047235 | −0.199202 | 0.169468 |
| Broader minus targeted INT correlation | 0.004078 | −0.176468 | 0.171405 |
| Period correlation: targeted-only score | 0.106761 | −0.056613 | 0.233207 |
| Period correlation: broader-assignment score | 0.463299 | 0.199466 | 0.488457 |
| Broader minus targeted period correlation | 0.356538 | 0.096049 | 0.444708 |

Under this procedure, the broader score has evidence of positive period
consistency and an improvement over the targeted-only score: both relevant
intervals remain above zero. This supports using the broader observations for
the next measurement phase, without attributing the entire improvement to a
particular mechanism or treating consistency as proof of true ability.

Both revised INT bands include zero, and their paired difference also includes
zero. The broader measure's greater observed consistency has not revealed a clear
INT association in these data. The band still spans potentially relevant negative
and positive associations, so a strong no-relationship or equivalence claim is not
supported. The INT comparison still contains just 49 credited events; expanding
coverage observations has not created additional interception information.

All three unweighted reference windows had zero negative predictions. During
resampling, negative predictions occurred in 62 full-window draws, 11 early draws
and 163 late draws, with maxima of four, two and four records respectively. They
were retained. These are counts of affected draws, not percentages of bad rows.

The optimized weighted projection was checked against direct weighted fits with
nonuniform game weights. Unweighted references reproduce the saved full-window
reference. Small verification draws reproduce all four reported point estimates,
the comparison cohorts, the 3,652/49 outcome counts and the random seed. These
verification draws were separate from the subsequent completed 1,000-draw analysis.
The resulting intervals and diagnostics are saved in
`data/processed/cb_route_comparison_uncertainty_2022.csv` and its metadata JSON;
the paired draws are also retained in Parquet.

## Next research gates

1. Preserve these revised results and evaluate the independent-season extension;
   the improved measurement is still based on only 2022 weeks 1–9.
2. Keep coverage selection and possible target avoidance distinct from a causal
   finding. Broader primary assignments still do not represent every coverage snap.
3. Resolve 2023 attribution, player credit and phase alignment before claiming an
   independent-season replication. More years remain substantive work, not an
   assumed property of the competition edition name.

The original research remains in progress. These results are a stronger interim
measurement check, not a completed answer or an instruction to confirm the thesis.
