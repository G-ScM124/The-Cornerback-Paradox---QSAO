# Conditional uncertainty for the fixed 2025 period comparison

December 6, 2026. The analyst has already computed main-cohort point correlations:
completion percentage early/late Pearson 0.4008, Spearman 0.3680; early completion
percentage versus late INT density Pearson −0.1980, Spearman −0.1420. Fix the
following procedure before inspecting the new uncertainty bands. This is an
exploratory follow-up, not an untouched confirmatory analysis.

- Preserve the [original measurement specification](coverage_outcomes_2025_specification.md).
- Keep the 63-CB main cohort from original exposure: at least 20 targets and five
  represented games in each period. Do not reselect players under draw weights.
- Form game-by-CB matrices of source targets, completions and INTs. Use all 134
  observed source games in each period, including zero contributions from games
  where a selected CB has no source record. This does not impute a missing player
  appearance as a real zero-opportunity appearance; it weights existing records.
- Draw 1,000 positive Dirichlet(1) game-weight vectors independently within each
  period; seed 42. All selected CB records in the same game share its weight.
- Recompute per-CB rates from weighted counts. Every CB remains equally weighted
  in the cross-player correlation; target counts are rate denominators, not CB
  correlation weights. Names and trade teams are not analysis keys.
- On shared draws report Pearson and Spearman for all three specified checks:
  completion percentage persistence; early completion percentage versus late INT
  density; INT density persistence. Spearman uses average ranks for ties.
- Save conditional 2.5th/97.5th draw percentiles and undefined-draw counts. A constant
  vector gives an undefined correlation, never zero. Do not clip correlations.
- Report point results for the previously specified 10/20/30-target eligibility
  rules, keeping the five-game rule fixed. Do not select a preferred threshold.

These are Bayesian-bootstrap bands conditional on observed game support, fixed
cohort, source labels and the specified proxy. They are not predictive bands,
proof of true CB ability or a full account of source selection, count attribution,
unobserved matchups or cross-game team dependence. Positive weights retain each
CB's observed support; they do not create unseen games or solve sparse INT counts.
The main cohort has only 50 recorded late-period INTs. The INT measure remains a
source count ratio with unverified exact play-set alignment, not an assigned-target
probability. No data field, source warning or previously saved outcome is changed.
