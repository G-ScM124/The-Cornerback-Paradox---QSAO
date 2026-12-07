# 2023 interception-opportunity supplement: descriptive checkpoint

December 6, 2026. Supporting play-level analysis, separate from the assigned-CB
coverage comparison. Actual INTs include every defensive position. Charting is
**FTN Data via nflverse**, joined to archived nflverse PBP. The
[specification](interception_opportunity_specification.md) records scope and limits.

## Counts and denominators

The defined REG 2023 pass universe contains 18,248 attempts in 272 games, weeks
1–18. All have known interception-worthy charting. It includes 4,141 attempts
without the downloaded tracking geometry; geometry is unnecessary for this question.

| Charted interception-worthy | No actual INT | Actual INT |
|---|---:|---:|
| False | 17,455 | 55 |
| True | 363 | 375 |

There are 738 flagged throws and 430 actual INTs. Their overlap is 375:

- P(INT given worthy) = 375/738 = 50.81%.
- P(worthy given INT) = 375/430 = 87.21%.

These differ because their denominators answer different questions. The 363
flagged throws without an INT are not automatically dropped picks; the 55 INTs
without the flag do not automatically identify exceptional defensive skill.

## Passer rates and uncertainty

The displayed passer cohort uses at least 100 original known-charting attempts:
48 passers. This descriptive cutoff does not ensure precise rates. Numerators
for INTs among worthy throws include only the worthy/INT intersection, not every
INT thrown by that passer. All-passer pooled rates retain the smaller passers too.

The 1,000-draw Bayesian bootstrap assigns shared positive weights to the 272
observed games, with all throws in a game receiving the same weight. Passers and
metrics share the same draws; seed 42. There are no undefined draws. Bands below
are conditional 2.5th/97.5th percentiles, not future-season prediction intervals.

| All-passer quantity | Observed percent | Conditional 95% band |
|---|---:|---:|
| Worthy throws / attempts | 4.04 | 3.74–4.36 |
| Actual INTs / attempts | 2.36 | 2.14–2.57 |
| Worthy INTs / worthy throws | 50.81 | 46.69–54.42 |

For example, Josh Allen's worthy-throw outcome rate is 18/25 = 72.0%, with a band
of 58.6–85.9%; Baker Mayfield's is 6/21 = 28.6%, with a band of 11.9–50.7%.
These are descriptive examples already visible in the count tables, not a
preselected confirmatory player comparison. No multiple-passer significance
ranking or pairwise-difference test is reported. Neither a difference in point
estimates nor interval overlap alone supplies a causal explanation.

The [figure](../reports/figures/passer_opportunity_uncertainty_2023.png) displays
the twelve passers with the most eligible attempts, rather than selecting extreme
rates. Parentheses show worthy INTs / worthy throws, the relevant denominator.
The dashed pooled rate is a reference, not an independent significance threshold.

## Interpretation and remaining gate

Opportunity frequency and realized interception frequency vary across observed
passer samples. Their variation warrants context and uncertainty checks, but does
not allocate outcomes to QB fault, CB skill or luck. The flags are retrospective
and may reflect the play's defense and outcome as well as offensive execution.
The public field definition does not supply independent causal-fault adjudication.

The game-weight procedure is conditional on observed support and source labels;
it cannot create unseen game types or fix charting bias. Positive weights preserve
sparse passers without making their evidence strong. Counts, games with worthy
throws and single-game event concentration accompany every saved passer band.

Do not use these same-season descriptive rates as an independently validated
expected-INT model or multiply them by inferred CB targets. The 2023 assigned-CB
exposure denominator remains unresolved. Assignment labels and original 2022
results are unchanged; final assignment-test weeks remain unscored.

## Retrospective temporal check: does passer context improve later predictions?

Using the [fixed temporal specification](passer_temporal_validation_specification.md),
all rates were frozen from weeks 1–9 (9,230 attempts, 136 games) before scoring
weeks 10–18 (9,018 attempts, 136 different games). Full-season descriptive results
were already inspected; this is not a blinded confirmatory experiment or a verified
live historical backtest. The archived charting snapshot may contain later revisions.

Three references were retained: early pooled actual-INT rate, early passer actual-INT
rate pooled toward that reference, and early passer worthy frequency combined with
the early pooled conditional INT rates. Both passer references use the fixed weight
of 100 pooled pseudo-attempts; that weight was not selected by evaluation loss.
Later charting and outcomes never enter predictions. All 87 later passers are
evaluated, including 1,377 attempts by passers without early observations, who receive
the pooled prediction. The prior descriptive 100-attempt filter is not applied here.

| Reference | Expected / observed INTs | Log loss | Brier score | Log-loss change from pooled, conditional 95% band |
|---|---:|---:|---:|---:|
| Pooled | 209.08 / 216 | 0.113058 | 0.023379 | 0 |
| Past passer INT | 203.63 / 216 | 0.113948 | 0.023420 | +0.000890 [0.000079, 0.001768] |
| Past passer worthy | 206.39 / 216 | 0.113601 | 0.023405 | +0.000543 [−0.000057, 0.001102] |

Lower losses are preferable. Both passer references have slightly higher observed
losses than pooled. The worthy-reference loss-change band includes zero; it provides
no demonstrated improvement in this check. The direct past-INT reference performs
worse under the fixed method and conditional evaluation-game bootstrap. The Brier
changes have the same qualitative interpretation. Bands use 1,000 paired ordinary
evaluation-game resamples, seed 42, without refitting early rates. They are different
from the earlier Bayesian descriptive bands and omit fitting/source-label uncertainty.

Retain pooled as the benchmark in this comparison. Descriptive between-passer
variation does not guarantee useful prediction in later games. This result does
not establish that passers are irrelevant or that every possible passer model
would fail. No new model search is warranted merely to obtain a preferred result.
The reference is not a validated expected-INT model for individual CBs, whose
assigned exposure is still unresolved. The 2022 assignment final test is untouched.

Run `OPENBLAS_NUM_THREADS=1 uv run --locked python scripts/validate_passer_context.py`.
Saved files are `data/processed/passer_temporal_validation_2023.csv`,
`passer_temporal_predictions_2023.parquet`, `passer_temporal_training_counts_2023.csv`,
`passer_temporal_game_losses_2023.parquet`, and the corresponding metadata JSON.

## Earlier descriptive reproduction and verification

```bash
uv run --locked python scripts/prepare_interception_opportunities.py
OPENBLAS_NUM_THREADS=1 uv run --locked python scripts/passer_opportunity_uncertainty.py
```

- `notebooks/07_interception_opportunities_2023.ipynb`: current analysis notebook;
  interactively added cells should be saved before closing.
- `data/processed/passer_opportunity_uncertainty_2023.csv`: all 48 passer summaries.
- `data/processed/pooled_opportunity_uncertainty_2023.csv`: all-passer references.
- `data/processed/passer_opportunity_draws_2023.parquet`: paired weighted draws.
- `data/processed/passer_opportunity_uncertainty_2023_metadata.json`: settings,
  support diagnostics, source/model/specification hashes and limitations.
- PNG/SVG figure: `reports/figures/passer_opportunity_uncertainty_2023.*`.

All 28 project tests pass, including weighted-game numerator checks, unknown-label
handling, pooled-cohort scope, temporal leakage boundaries and reproducibility. The existing open notebook was
not overwritten to insert these new outputs.
