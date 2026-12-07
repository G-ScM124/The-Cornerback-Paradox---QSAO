# Measures and analysis

## Positioning in football terms

The 2022 analysis asks how close a cornerback stays to his recorded receiver at
pass release, relative to the spacing usually seen in similar situations. The
broader reference includes measured non-interception assignments on completed
and incomplete passes, including assignments to receivers who were not targeted.
It does not replace a recorded assignment with the nearest defender.

For the assigned pair at the same release frame, separation in yards is

$$d_i=\sqrt{(x_{CB,i}-x_{WR,i})^2+(y_{CB,i}-y_{WR,i})^2}.$$

The reference models route, man/zone scheme and the assigned receiver's depth
relative to the snap position. It then adds a receiver-by-scheme residual correction,
shrunk toward zero with a smoothing weight of 10. Both stages exclude the evaluated
cornerback's observations. Receiver context therefore represents what other CBs
allowed against that receiver in the available sample, not a career receiver grade.
Unsupported contexts remain flagged.

Adjusted separation is observed distance minus this reference:

$$a_i=d_i-\widehat d_{i,-CB}.$$

A negative value means tighter positioning than the reference predicts. The
cornerback score averages eligible adjusted separations. Release positioning is
used because arrival events are less consistently recorded, particularly on
incompletions. Route, role, timing and recorded assignment errors still matter.
The targeted-only pilot and broader assignment reference remain distinct analyses.

## Outcomes and denominators

| Outcome | Meaning |
|---|---|
| Assigned-target INT rate | Interceptions credited to the CB on eligible recorded target assignments, divided by those target opportunities |
| All credited INT count | Credited interceptions in the relevant participation window; not interchangeable with assigned-target INTs |
| Target percentage | Recorded primary targets divided by assignments with known target status; lower/upper bounds retain unknown status |
| Non-INT pass-defense rate | Recorded pass-defense credits on eligible primary-target completion/incompletion records |
| Completion percentage | Completions divided by eligible source-attributed targets for that analysis |
| Contextual excess INT | Observed interceptions relative to a predictive throw-context expectation; not causal blame |

A defender cannot accumulate an interception on an assignment that is never
thrown at. Target-choice analyses explore this opportunity channel, but the
available measurements do not establish that tighter coverage causes fewer
targets or explain a particular cornerback's interception total.

## Comparisons and uncertainty

Pearson correlations summarize linear associations; Spearman correlations summarize
rank associations. Early/later comparisons separate the measurement and outcome
windows. In 2022, these are weeks 1–4 and 5–9. Cohort membership is held fixed within
each specified comparison, rather than changing to improve a result.

Positive game-weight draws propagate uncertainty through the specified calculations,
including reference refits where applicable. Rows from a game share its draw weight.
The original period-normalized and later independent-period weighting procedures
are retained separately. The ledger records the method, requested/valid/undefined
draw counts and interval endpoints. These are conditional uncertainty intervals;
they cannot generate unseen interception events or solve source selection bias.
They are not simultaneous confidence statements across all comparisons.

Receiver context, coverage-depth sensitivities, threshold sensitivities and alternative
denominators test how dependent conclusions are on the measurement choices. They
are related analyses of overlapping observations, not additional independent studies.

## Why seasons are separate

2022 provides recorded matchups and tracking coordinates. The 2023 supplements use
throw context and selected-player tracking, without a validated responsible-CB
mapping. The 2024 and 2025 comparisons use completion outcomes as a coarser proxy.
Their exposure definitions and available windows differ. A pooled correlation would
mix those definitions unless a new harmonized design were specified and validated.

## Assignment validation

A frozen movement model is evaluated on reserved 2022 games against provider-recorded
assignments. Overall agreement is 90.4%, but falls to 37.5% for recorded separation of
10+ yards, with 5.91 yards mean absolute distance error in that band. Agreement with
recorded labels is not independently verified football responsibility, and these
results do not justify treating a proximity-based 2023 assignment as equivalent.

The code retains the numerical definitions and provenance of the saved fits. The
complete [ledger](../data/processed/numerical_study/all_results.csv),
[result catalog](../data/processed/numerical_study/result_catalog.csv) and
[sample support](../data/processed/numerical_study/sample_support.csv) identify the
specific samples, methods and source tables behind the summaries.
