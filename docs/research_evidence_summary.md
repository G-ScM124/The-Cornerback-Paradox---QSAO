# Cornerback Paradox: consolidated research evidence

**Research question:** Does interception rate identify strong cornerback coverage?

**Status:** reproducible exploratory findings across distinct data branches;
the broad question remains unresolved. This is an analytical checkpoint, not
article copy, a final CB ranking, or a claim that the working hypothesis is proven.

## Current interpretation

The 2022 tracking analysis found a near-zero observed association between the
contextual coverage proxy and assigned-target interception rate. The separate
2024 and 2025 outcome-proxy comparisons found weak negative associations, each
attenuated after controlling linearly for early target depth. The relevant raw
and partial association bands include zero. Completion percentage showed little
early/late consistency in 2024, limiting confidence in it as a stable coverage
measure. The planned 2024 checks are complete; the broader thesis remains open.

These analyses have not established a clear relationship between the selected
coverage proxies and interception rates in their defined samples. They also do
not establish that the relationship is absent, that interceptions are useless,
or that QB mistakes or luck explain most interceptions. The useful conclusion
is bounded: interception rates alone have not been validated here as a close
measure of coverage quality. Further claims depend on the measurement limits below.

## CB-level association evidence

All coefficients below are Pearson; brackets are conditional 95% Bayesian-bootstrap
bands from the saved analyses. Lower coverage-proxy values are the favorable
direction, so a negative coefficient is in the hypothesized direction.

| Analysis | Sample and measurement | Pearson [conditional 95% band] | Interpretation |
|---|---|---:|---|
| 2022 tracking, main | 94 CBs; weeks 1–9; adjusted broader-assignment separation vs actual CB INTs per recorded primary-or-secondary target | -0.047 [-0.199, 0.169] | Near-zero point association; uncertainty permits relationships in both directions |
| 2024 outcome proxy, main | 60 CBs; early completion percentage allowed vs later recorded INTs per 100 source targets | -0.165 [-0.303, 0.103] | Weak negative point association; band includes zero |
| 2024 early-depth sensitivity | Same 60 CBs; partial Pearson controlling early target-weighted aDOT | -0.032 [-0.234, 0.197] | Near-zero point association; substantial uncertainty remains |
| 2025 outcome proxy, main | 63 CBs; early completion percentage allowed vs later recorded INTs per 100 source targets | -0.198 [-0.314, 0.079] | Weak negative point association; band includes zero |
| 2025 early-depth sensitivity | Same 63 CBs; partial Pearson controlling early target-weighted aDOT | -0.144 [-0.293, 0.144] | Some observed attenuation; association remains uncertain |

Each partial result is a sensitivity on its season's same data, **not an additional
independent study**. The 2024 and 2025 windows repeat the same protocol, but players
recur across seasons; do not pool them as independent CB populations. The 2022
tracking and 2024/2025 outcome measures, definitions and timing also differ:
do not describe either outcome-proxy result as an exact tracking replication.
The main studies test rates/count ratios, not whether raw interception totals or
award leaderboards rank the universally best CBs.

## Measurement checks

| Check | CBs | Pearson [conditional 95% band] |
|---|---:|---:|
| 2022 broader separation score, early vs late | 68 | 0.463 [0.199, 0.488] |
| 2024 completion percentage allowed, early vs late | 60 | 0.071 [-0.171, 0.245] |
| 2024 INT density, early vs late | 60 | 0.128 [-0.092, 0.314] |
| 2025 completion percentage allowed, early vs late | 63 | 0.401 [0.080, 0.434] |
| 2025 INT density, early vs late | 63 | 0.042 [-0.166, 0.268] |

Positive coverage-proxy period associations can be encouraging measurement checks,
not proof of true ability. The near-zero 2024 completion-consistency estimate
is a limitation, not evidence that true CB ability itself lacks persistence.
No formal between-season consistency difference test has been performed.
The 2022 broader score was more consistent than a
targeted-only score on the same cohort; averaging more observations and reducing
selection are not separated. No latent-reliability correction is justified.
The 2025 INT persistence estimate is near zero with substantial uncertainty; no
formal paired test of a difference between the persistence correlations is reported.

Retain the 2024 rank result too: INT persistence Spearman is
0.1713 [0.0630, 0.2915],
with a band above zero, while its Pearson band includes zero. This modest rank
association should not be erased by a claim of uniformly absent persistence or
promoted into a claim of strong predictive ability.

The 2024 main point association stays negative under every single-CB omission
(-0.2137 to -0.1039), matching Gavin's independent notebook check.
This rules out one CB being necessary for its observed negative sign, not
sampling uncertainty, source error or measurement bias. The 10/20/30-target
main-association Pearson values are −0.1793, −0.1651 and −0.1594; the main cohort
remains fixed at 20. Depth adjustment moves the point estimate close to zero,
but the partial-minus-raw band includes zero; no causal share explained is claimed.

The 2025 main point correlation stays negative under every single-CB omission
(−0.2359 to −0.1338). That addresses single-observation influence, not all sampling
uncertainty. Early completion percentage and early aDOT correlate at −0.6749.
The partial-minus-raw change is +0.0537 [−0.0525, 0.1351]; it is not a causal share
attributable to depth. The prespecified 10/20/30-target sensitivity cohorts are
reported in full; the 20-target main cohort is unchanged.

## Bounded 2022 positioning validation

The fixed 68-CB check relates early broader adjusted separation to later non-INT
primary-target outcomes, with an early-only reference refitted in every draw.

| Later outcome | Expected sign | Pearson [conditional 95% band] |
|---|---|---:|
| Recorded PD per 100 non-INT primary targets | Negative | -0.231 [-0.320, -0.007] |
| Completion percentage on non-INT primary targets | Positive | 0.157 [-0.065, 0.266] |

Both point signs agree with the expected directions. The PD band is below zero;
its Spearman band is also below zero. Both completion bands include zero.
This provides some support through later recorded disruption and inconclusive
evidence through completions. It supports a provisional positioning interpretation,
not a complete CB grade or proof of the INT thesis. Both outcomes share a selected
target denominator, and this is the same historical season, not an independent
validation study. No formal PD-versus-INT correlation difference is claimed.

All 1,000 draws are valid for both correlation methods. Ten draws have negative
early reference predictions, at most two rows per draw, retained without clipping.
The numerical exercise now ends as specified; no new controls or cutoffs are
selected from these results. The next work is final synthesis of the completed
exploratory scope, with broader responsibility/causal questions labeled future work.

## 2023 throw-level context: a different question

The defined full-season PBP/FTN universe contains 18,248 eligible
attempts in 272 games. It includes all defensive
positions, not only CBs, and retains attempts without tracking. Charting is
**FTN Data via nflverse**; the worthy flag is a retrospective judgment.

- Charted-worthy throws: 738; actual INTs: 430; overlap: 375.
- P(INT given worthy) = 375/738 = 50.81%.
- P(worthy given INT) = 375/430 = 87.21%.

Those percentages have different denominators. Neither identifies the fraction
of interceptions caused by QB mistakes. A worthy throw without an INT is not
automatically a dropped pick; an unflagged INT is not automatically exceptional
CB skill. The charting rubric does not independently adjudicate causal fault or
guarantee independence from the observed outcome.

The retrospective temporal check froze references from weeks 1–9 and scored
weeks 10–18. Pooled log loss was 0.113058, versus
0.113948 for past passer INT and
0.113601 for past passer worthy. Neither fixed passer
reference improved observed loss; the worthy-reference change band included zero.
Keep pooled as the benchmark in that comparison. This does not show that all
passer models would fail or that passers do not matter. It supplies no validated
individual-CB expected-INT adjustment.

## 2022 charted-context bridge

All 3,652 target records for the fixed 94-CB cohort joined to charting, with 49
actual CB INT credits verified against PBP. Of those credits, 44 carry the worthy
flag. There are 265 flagged assignment records, but only 3,562 distinct plays;
shared assignments can repeat a play-level flag without giving each CB an exclusive
opportunity. The pooled 44/265 figure is therefore not comparable to the all-defender
2023 throw-level conversion rate as though they measured the same event.

Ten CBs have zero flagged records, 65 have one to four, 19 have five to nine,
and none has ten. Keep this as pooled context. Do not build stable per-CB
conversion rankings or causal skill/luck adjustments from those counts.

## What remains before stronger claims

1. **Coverage measurement and scope:** separation, completion outcomes and average
   depth are proxies. No complete measure of the best CBs has been established.
   The 2022 window is nine weeks; the 2024/2025 outcome proxy is coarse and only partly
   contextualized. Receiver quality, QB, scheme, role and target selection remain.
2. **Independent tracking replication:** 2023 responsibility labels are unavailable.
   The movement model improves source agreement but struggles with wide primary
   distances; case plots also raise unresolved source-label ambiguity. No automatic
   relabeling was performed. Timing equivalence between editions is not established.
   The reserved 2022 assignment-model final test remains unscored.
3. **Source coverage and credit:** the 2025 CB source covers 268 of 272 games and
   is not a census of every CB appearance. Two player-games have completions plus
   INTs exceeding targets; eight have positive yards with zero completions; 171
   have missing yards. Values were retained, not corrected by assumption. Later
   INT density is a source ratio, not a verified assigned-target probability.
   For 2024, the matched candidate pool spans 267 of 272 upstream games. The
   validated comparison scope retains six count-partition warnings, four yardage
   warnings and 67 missing-yardage rows. Three unresolved exposure contradictions
   outside every prespecified cohort still block an unrestricted season table.
4. **Current-season extension:** the 2026 candidate exposure discrepancies remain
   unresolved; those data are not silently promoted into the analytical tables.
5. **Inference:** conditional game-weight bands do not solve sparse INT counts,
   source error, selected cohorts, missing appearances or cross-game dependence.
   Exploratory diagnostics and sensitivities are labeled; no equivalence test or
   causal decomposition has been established.

The present work supports a carefully scoped exploratory research account. The
original broad question remains open; stronger claims require progress on these
specific measurement and validation gaps. Adding years without comparable
measurements does not by itself resolve them.

## Source map and reproduction

- [2022 broader-route results](route_measurement_results_2022.md): main tracking
  comparison and its revised uncertainty; the targeted-only pilot is historical.
- [2023 opportunity results](interception_opportunity_results_2023.md): counts,
  passer summaries, descriptive bands and temporal comparison.
- [2022 CB context bridge](cb_opportunity_bridge_2022.md): aligned assignments,
  player credit and sparse individual support.
- [2025 results](coverage_outcomes_2025_results.md): raw comparison, all specified
  thresholds, influence diagnostics and the single depth sensitivity.
- [2024 replication results](coverage_replication_2024_results.md): same-method
  60-CB comparison, conditional uncertainty, thresholds and influence checks;
  [source audit](coverage_replication_2024_preparation.md) retains unresolved rows.
- [2022 positioning validation](coverage_validation_2022_results.md): early score
  versus later non-INT PD and completion outcomes; completed bounded check.
- [Assignment movement results](assignment_movement_results.md) and
  [case-review packet](assignment_case_review_2022.md): unresolved attribution gate.
- [2026 data-quality review](data_quality_2026.md): unpublished candidate issues.
- [Numeric CB evidence ledger](../data/processed/research_evidence_summary.csv):
  twelve labeled Pearson comparisons with source-file references; not pooled analysis data.

Regenerate this ledger and note with
`uv run --locked python scripts/build_evidence_summary.py`. It reads saved outputs,
fits no models, and changes no source data or notebooks. Notebook 02 contains the
analyst's 2025 work, 04 the broader 2022 work, 07 the 2023 supplement and 08 the
2024 same-method replication; notebook 09 contains the bounded positioning validation. Keep the
question, unit, numerator, denominator, cohort, point result and uncertainty
visible when interpreting or handing these results to writing/marketing.
