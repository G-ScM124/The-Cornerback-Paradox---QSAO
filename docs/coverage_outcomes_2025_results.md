# 2025 coverage-outcome comparison: results checkpoint

December 6, 2026. Separate outcome-proxy analysis, not a replication of the 2022
tracking measure. The analyst computed the first two point comparisons in notebook
02. The [measurement specification](coverage_outcomes_2025_specification.md) and
[uncertainty procedure](coverage_outcomes_2025_uncertainty.md) document this exploratory
comparison. No proxy, threshold or additional model was selected to obtain its sign.

## Fixed sample and measurements

The main sample has 63 CBs with at least 20 source targets and five represented
games in each period: weeks 1–9 and 10–18. It contains 2,434 early and 2,217 late
source targets, with 47 and 50 recorded INTs respectively. The source is the
previously prepared 2025 sample, not a census of all CB appearances.

Coverage proxy: source completion percentage allowed, unadjusted for matchup,
scheme, target depth or QB. Lower is the favorable direction. INT density:
recorded INTs per 100 source-attributed targets; exact numerator/denominator play
alignment is unverified. Different periods prevent direct same-play mathematical
coupling. They do not establish causal effects or identify true coverage ability.

## Main results and conditional 95% bands

| Comparison | Pearson | Pearson band | Spearman | Spearman band |
|---|---:|---:|---:|---:|
| Completion percentage: early vs late | 0.401 | 0.080 to 0.434 | 0.368 | 0.050 to 0.415 |
| Early completion percentage vs later INT density | −0.198 | −0.314 to 0.079 | −0.142 | −0.230 to 0.083 |
| INT density: early vs late | 0.042 | −0.166 to 0.268 | −0.012 | −0.152 to 0.055 |

The 1,000 positive game-weight draws are independently generated within each
period, shared across CBs and statistics, seed 42. The main cohort stays fixed.
All six statistics have 1,000 valid draws and zero undefined draws. Correlations
give each CB equal weight. The bands are empirical percentiles of nonlinear
weighted-rate statistics, so they need not be symmetric around the point estimate.
They are conditional Bayesian-bootstrap bands, not symmetric normal intervals,
future-season predictions, or complete uncertainty about charting and selection.

The completion-rate proxy has a positive period association under this procedure.
Its association with later INT density is weakly negative in the point estimate,
in the hypothesized direction, but its band includes zero. Do not relabel that
point result as literally no association, or claim a clear negative population
relationship. The INT-density persistence estimate is near zero with considerable
uncertainty. No paired test of a difference between persistence correlations is
reported, and the observed consistency comparison is not a latent-reliability model.

## Previously specified threshold sensitivity

Each threshold retains the five-observed-game requirement in each period.

| Targets each period | CBs | Completion persistence, Pearson | Early completion vs late INT, Pearson | INT persistence, Pearson |
|---|---:|---:|---:|---:|
| 10 | 77 | 0.282 | −0.154 | 0.002 |
| **20 (main)** | **63** | **0.401** | **−0.198** | **0.042** |
| 30 | 36 | 0.489 | −0.045 | 0.065 |

The main cross-period association stays weak and varies with cohort eligibility.
These are different selected cohorts; changes cannot be attributed purely to
more measurements. Thresholds were not changed to select a preferred result.
Sensitivity bands were not computed for the other cohorts.

## Influence and single-depth sensitivity

The analyst's leave-one-CB-out diagnostic keeps the unadjusted Pearson negative
throughout: −0.2359 to −0.1338. Omitting Jaycee Horn or Derek Stingley Jr. weakens
it most, to −0.1338 and −0.1353 respectively. No single omission reverses the
direction, but magnitude changes. These are diagnostic exclusions, not a new
eligibility rule; all 63 CBs remain in the main analysis. This does not eliminate
sampling uncertainty or establish that multiple influential observations could
not matter together.

Early source completion percentage and early target-weighted aDOT correlate at
Pearson −0.6749 and Spearman −0.6843 on the same 63 CBs. Raw completion percentage
therefore carries substantial variation associated with target depth, not only
coverage and other player/context differences.

The analyst residualized both early completion percentage and late INT density
against an intercept plus early aDOT, then correlated the residuals. This is one
exploratory linear context sensitivity, leaving the original unadjusted result
primary. The [sensitivity procedure](coverage_depth_sensitivity_2025.md) reuses
the identical 1,000 paired game-weight draws, recomputes early depth and both
rates, and refits both equal-CB-weight projections per draw.

| Statistic | Estimate | Conditional 95% band |
|---|---:|---:|
| Unadjusted Pearson | −0.1980 | −0.3140 to 0.0788 |
| Partial Pearson controlling early depth | −0.1443 | −0.2926 to 0.1442 |
| Partial minus unadjusted | +0.0537 | −0.0525 to 0.1351 |

All three rows have 1,000 valid and zero undefined draws. The unadjusted draws
reproduce the previous saved main comparison exactly. Adjustment weakens the
negative point estimate somewhat; the coefficient-change band includes zero.
Do not interpret the change as a causal share attributable to depth. Both raw
and partial association bands include zero and modest negative relationships.

Early average depth does not capture nonlinear per-target difficulty, QB/WR
quality, scheme, later target mix or pure CB ability. It can reflect player role
and target selection; treating it as an exogenous causal confounder is not
established. Do not extend the model search to select a preferred sign. Retain
the prespecified raw result and this explicitly labeled sensitivity together.

Saved outputs: `data/processed/cb_coverage_depth_sensitivity_2025.csv`,
`cb_coverage_depth_draws_2025.parquet`, and the corresponding metadata JSON.
Reproduce with `OPENBLAS_NUM_THREADS=1 uv run --locked python scripts/coverage_depth_sensitivity_2025.py`.

## What the combined 2025 checks support

This adds a more recent, separate CB-level comparison to the 2022 release-separation
pilot and the 2023 play-level charting supplement. The methods and estimands differ;
do not pool their coefficients or describe this as an exact replication. The
2025 point result is weakly negative rather than exactly zero. Its uncertainty,
sparse INTs, source coverage gaps and coarse unadjusted proxy prevent a definitive
answer about whether interception rate identifies the best cornerbacks.

Nothing here quantifies the causal share of interceptions due to QB mistakes,
CB skill or luck, or establishes QB avoidance. The two source count-partition
warnings, eight yardage warnings and missing yardage remain unchanged. No individual
CB ranking is produced. The 2026 exposure issues and 2023 assignment limitations
remain unresolved, and the 2022 assignment final test is still unscored.

## Reproduce and inspect

Run `OPENBLAS_NUM_THREADS=1 uv run --locked python scripts/coverage_period_uncertainty_2025.py`.
Then load `data/processed/cb_coverage_period_uncertainty_2025.csv` in notebook 02.
The source period pairs and original player-game table are unchanged.

- `cb_coverage_period_uncertainty_2025.csv`: six point/band rows.
- `cb_coverage_period_draws_2025.parquet`: shared draws for all six statistics.
- `cb_coverage_period_sensitivity_2025.csv`: all specified point sensitivities.
- `cb_coverage_period_uncertainty_2025_metadata.json`: cohort, support and hashes.

Files are under `data/processed/`. Tests check tie-aware correlation arithmetic,
undefined denominators, shared game weights and reproducibility. The open notebook
was not overwritten; save interactively added analysis cells before closing it.
