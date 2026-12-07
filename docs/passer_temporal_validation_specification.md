# Retrospective temporal validation of passer context, 2023

December 6, 2026, before computing these predictive losses. Full-season count
tables and descriptive bands have already been inspected, so this is a
retrospective temporal check, not a newly blinded confirmatory experiment.

## Purpose and boundary

Determine whether early-season passer information improves predictions of actual
INTs in later games relative to a common pooled rate. This is an all-defender,
play-level supplement. It does not identify causal QB fault, individual CB
opportunities or assigned-target credit. The 2022 assignment final test remains
unscored and is unrelated to this 2023 split.

- Train/reference window: weeks 1–9, 9,230 eligible attempts in 136 games.
- Evaluation window: weeks 10–18, 9,018 attempts in 136 different games.
- Keep every eligible evaluation passer, including sparse and previously unseen
  passers; do not reuse the descriptive 100-attempt eligibility cutoff.
- Freeze all rates before evaluation. No later-game charting flags or outcomes
  enter any predicted probability. Early charting is retrospective information
  from the past window, not a claim of causal or outcome-independent assessment.
- Source snapshot is historical; charting as it existed on each actual game date
  was not archived. Therefore do not present this as a verified live backtest.

## Three fixed references

Let N, W, I and J denote early attempts, charted-worthy throws, actual INTs, and
the worthy/INT intersection. Lowercase subscripts q denote early passer counts.
Use one fixed pooling weight k=100 for both passer references. It represents 100
pooled pseudo-attempts; it is not the descriptive display cutoff or a fitted value.
No search over k, features, split points or result-driven exclusions is performed.

1. **Pooled:** p = I/N for every later attempt.
2. **Past passer INT:** p_q = (I_q + k I/N)/(N_q+k).
3. **Past passer worthy:** first w_q = (W_q + k W/N)/(N_q+k). Then
   p_q = w_q (J/W) + (1-w_q) ((I-J)/(N-W)).

The third reference uses a passer's pooled early worthy frequency and pooled
early conditional INT frequencies. It does not use the later throw's worthy
flag. For an unseen passer, N_q=W_q=I_q=0 and both passer references reduce to
the early pooled actual-INT rate. The conditional worthy and not-worthy rates
require both categories in the early data; stop if unsupported rather than invent
one. No passer identity is guessed from names.

## Evaluation

On the identical 9,018 later attempts, report observed/expected INT counts,
mean Bernoulli log loss and mean Brier score. Lower losses are preferable.
Expected-total agreement alone does not establish predictive discrimination or
calibration. No individual-CB expected interception numerator is produced.

For each reference, report paired changes from pooled loss with 95% percentile
bands from 1,000 resamples of the 136 evaluation games, seed 42. Each resample
draws whole games with replacement, using the same weights for all references.
Keep fitted early rates fixed. The bands are conditional on the fitted references
and observed evaluation support; they omit refitting/training and source-label
uncertainty. They are ordinary game-cluster bootstrap bands, distinct from the
earlier positive-weight Bayesian descriptive bands.

Retain all three comparisons regardless of direction. A loss difference below
zero is observed improvement; an interval including zero leaves that improvement
uncertain under this procedure. This fixed comparison is not evidence that every
possible passer model succeeds or fails. It cannot resolve coverage assignment
or justify multiplying these probabilities by unvalidated CB-target counts.
