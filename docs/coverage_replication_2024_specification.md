# Fixed 2024 replication of the 2025 coverage-outcome design

Recorded before collecting or calculating the 2024 CB period results. This is a
same-provider, same-method season comparison, not a replication of the separate
2022 tracking-separation measure. The original broad coverage question remains open.

## Source and preparation

Collect weekly PFR advanced defense, weekly NFL rosters and defensive snap counts
from the existing public nflverse release paths for 2024. Archive source bytes,
URLs, HTTP metadata, schemas and SHA-256 hashes in a separate dated directory.
Do not overwrite the protected 2025 source, tables or statistical results.

Use the same weekly CB definition: regular-season defensive records matched by
PFR player ID, team and week to roster `depth_chart_position == CB`. Join snap
counts by game/player/team. Preserve raw values and documented corrections; do
not invent exposures or transfer 2025-specific corrections into 2024. Confirmed
key conflicts and unresolved required exposure contradictions stop the build.
Report upstream coverage and unmatched rows; absence is not zero participation.

Retain source-count warnings exactly as in 2025: completions plus recorded INTs
may not partition a common target set. Do not subtract all INTs from targets to
manufacture a non-INT completion denominator. Preserve missing yardage and flag
positive yards with zero completions. Yardage is not a new fitted coverage score.

## Frozen periods, measurements and cohort

- Early weeks 1–9, late weeks 10–18; regular season only.
- Aggregate by player ID and period, combining represented teams for trades.
- Main cohort: at least **20 source targets and five represented games in each
  period**. Report 10/20/30 target support with the same five-game rule. Do not
  change the main threshold in response to cohort size or correlations.
- Completion percentage allowed = 100 * summed completions / summed targets.
- INT density = 100 * recorded INTs / source targets. This remains a descriptive
  source count ratio, not verified interception probability on assigned targets.
- Target-weighted source aDOT is descriptive depth context. Positive-target
  missing depth remains missing; report any resulting sensitivity-sample limits.
  Do not silently remove players from the main raw comparison.
- Zero denominators are undefined, not zero. Do not average weekly percentages.

## Same planned comparisons

On the fixed cohort, report Pearson and Spearman for:

1. Early versus late completion percentage (measurement consistency).
2. Early completion percentage versus late INT density (main association).
3. Early versus late INT density (outcome consistency diagnostic).

Then report the same single exploratory depth sensitivity: partial Pearson
between early completion percentage and later INT density, residualizing both
on an intercept plus early target-weighted aDOT. No new controls, nonlinearities
or eligibility cutoffs are selected based on results. If depth is incomplete,
report the affected sample explicitly and compare raw/partial on matched rows;
retain the original full main raw comparison.

For conditional uncertainty use 1,000 positive Dirichlet(1) game-weight draws
independently within periods, seed 42, shared across CBs and comparisons; retain
fixed original eligibility, equal CB weights, and undefined-draw counts. Recompute
rates and depth and refit projections in each partial-correlation draw, exactly
as specified for 2025. All observed source games in each period define the weight
universe. Report original denominators and sparse INT support.

The same planned influence diagnostic omits each CB once without redefining
the retained cohort. Sensitivity thresholds are reported together, not selected
for the preferred sign. No result is required to confirm the working hypothesis.

## Interpretation and completion criteria

Compare 2024 and 2025 side by side with their distinct samples and game coverage.
Do not pool CB-season rows as independent: players recur across seasons. A new
pooled estimator would need its own dependence-aware design. Similar point signs
are not proof of a common population effect; differing results must be retained.

Completion of this replication means validated source construction, all fixed
comparisons, uncertainty and sensitivity reporting, and a documented interpretation.
It does not mean achieving statistical significance or obtaining a chosen sign.
The completion-based proxy remains affected by matchup, role, QB, WR, scheme and
target selection. A repeated outcome-proxy result does not establish a complete
measure of CB ability or solve the 2023 tracking-assignment limitation.

Preparation and helper implementation are delegated to the assistant. Gavin runs
and interprets the new notebook calculations. The assistant should not inspect
new 2024 correlations while preparing the count and eligibility checkpoints.

## Source-scope amendment before any new correlations

The archived full-season build stops on three targets/zero-defense-snap conflicts:
Corey Ballentine (week 2), Tremon Smith (week 8), Michael Davis (week 18). No snap
or target is corrected by assumption. All three players fail the already fixed
five-represented-games requirement in at least one period, even using their full
reported records. They are outside **all** 10/20/30-target comparison cohorts.

Keep the full build failed and all candidate records in staging. Independently
validate all player-games belonging to the union of the three prespecified
eligible cohorts. This is the lowest (10-target) eligible group; it is a superset
of the main 20-target and 30-target groups. Stop if any unresolved exposure belongs
to that union. Compare candidate versus validated player-ID sets at every fixed
threshold and require exact equality before releasing the scoped analysis tables.

This publishes a validated **comparison-scope** table, not an unrestricted 2024
CB-season table. No problematic row is silently zeroed or removed to change a
qualifying player's rates. All out-of-scope records and problems remain auditable.
The amendment addresses irrelevant full-source blockers before observing any
association and does not tune eligibility. It cannot resolve the underlying
provider disagreements or source omissions.
