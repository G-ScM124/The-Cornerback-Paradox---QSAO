# Independent-season supporting comparison: 2025 coverage outcomes

December 6, 2026, before computing the new period correlations. This is a separate
observed-outcome proxy analysis, not a replication of 2022 release separation or
proof of underlying CB ability. The 2023 assignment extension remains unresolved.

## Why this next step

The original 94-CB sample has only 265 charted-worthy assignment records: ten CBs
have zero, 65 have one to four, 19 have five to nine, and none has ten. Do not build
stable individual conversion rankings or an adjusted expected-INT model from those
counts. Keep that evidence as pooled context. The 2023 fixed temporal passer models
also failed to improve observed prediction loss over pooled in their specified check.

The already prepared 2025 PFR-advanced-stat CB sample supports a distinct, more
recent comparison. Use early completion percentage allowed as a limited coverage-
outcome proxy, and compare it with later recorded INTs per 100 source-attributed
targets. Separate periods prevent an interception in the outcome period from also
entering the early completion-rate numerator/denominator on the same play.

## Frozen measurements and eligibility

- Input: `data/processed/cb_game_2025.parquet`, 1,812 observed player-games for 203
  source-era weekly roster CBs, across 268 of the 272 source games. This is not a
  census of every CB appearance or every coverage assignment.
- Early: weeks 1–9. Late: weeks 10–18. Retain all source rows and aggregate by
  player ID and period, combining teams for a traded player.
- Main cohort: at least **20 source targets and five represented games in each
  period**. Report target-threshold support at 10, 20 and 30 with the same five-
  game requirement; 20 remains main regardless of observed associations.
- Completion percentage allowed: 100 * source completions allowed / source targets.
- INT density: 100 * recorded INTs / source targets. This is a source count ratio,
  not a verified conditional probability on a common assigned-target play set.
- Compute rates from summed counts, never the average of weekly percentages.
  Zero denominators remain missing. Preserve missing source values and source rows.
- Report target-weighted source aDOT for each period as descriptive context; its
  source values are rounded and describe average target depth, not receiver matchup
  difficulty or a statistical adjustment. Missing positive-target depth stays missing.

## Planned comparisons

On the same fixed main cohort report Pearson and Spearman for:

1. Early versus late completion percentage allowed (period consistency).
2. Early completion percentage allowed versus late INT density (main association).
3. Early versus late INT density (descriptive INT period consistency).

Lower completion percentage is the favorable direction for the first proxy. If
it identifies something relevant to later INT production, a negative association
with late INT density would be consistent with that expectation. Absence of such
an association would not prove that INTs fail to identify true coverage ability.
Scheme, QB, receiver, depth, role, selection and measurement noise remain relevant.

Start with period totals and cohort support. Do not choose thresholds, proxy or
additional models to obtain the intended correlation. This is exploratory research
with a fixed next comparison, not a newly blinded confirmatory experiment. Do not
issue a final CB ranking or pool different-year/proxy measurements as identical.

## Source-count and missingness warnings

The 2025 source has two player-games where completions plus recorded INTs exceed
targets. Those fields therefore cannot safely be assumed to partition one target
set; retain the original values and interpretation limits rather than subtracting
all INTs from targets to invent a non-INT completion denominator. No count is
corrected by this preparation. Completions/targets alone still satisfy their
necessary nonnegative and within-target count checks in this input.

There are also eight player-games with positive reported yards but zero reported
completions, and 171 with missing yards. Without adjudication, do not calculate a
new coverage score from yardage, fill missing yards with zero, or call observed
yardage sums complete. The source diagnostics are preserved separately. The helper
does not change previously validated source or processed tables.

PFR defines defensive targets as times targeted as a defender, completion
percentage allowed on targets, and DADOT as average target depth. Those definitions
do not independently resolve the count discrepancies or identify exclusive INT
responsibility. Source: [PFR advanced-stat definitions](https://www.pro-football-reference.com/about/advanced_stats.htm),
checked December 6, 2026. Original archive provenance and gaps remain documented in
`docs/data_provenance.md`. The 2026 exposure issues remain unresolved and those
candidate tables are not promoted by this 2025 analysis.
