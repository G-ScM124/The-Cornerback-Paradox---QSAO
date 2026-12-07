# Bounded validation of the existing broader coverage proxy

Recorded before inspecting these new cross-period outcome correlations. This is
an exploratory validation exercise within the existing 2022 sample, not a blinded
confirmatory study or an independent season replication.

## Question and candidate

Does tighter context-adjusted release positioning in weeks 1–4 line up with
non-interception coverage outcomes in weeks 5–9?

Use the existing broader recorded-assignment measure as the candidate. It has
explicit source matchups, route/receiver/scheme/depth context, includes untargeted
assignments and already showed positive period consistency. That is a reason to
validate it further, not proof of coverage ability. It is not chosen for a strong
INT correlation: its already observed INT association is near zero. The 2024/2025
completion-based analyses remain separately reported supporting comparisons.

## Frozen input and cohort

- Prepared 2022 route context: usable recorded primary assignments, C/I plays,
  weeks 1–9, 18,215 rows for 186 CBs. Exclude INT plays from the measurement.
- Reuse the original 94-CB pilot membership. Retain its previously used 68-CB
  period cohort: at least ten measured primary-target C/I assignments in **each**
  of weeks 1–4 and weeks 5–9. Do not choose a new sample after seeing outcomes.
- Refit the existing leave-CB-out reference using **weeks 1–4 only**: additive
  assigned route, Man/Zone/Other, assigned receiver's own release-depth band;
  then other-CB receiver-by-scheme residual pooling with fixed weight 10.
- Average adjusted separation over every usable recorded early assignment for
  each CB, including untargeted and unknown-target-status assignments. Lower
  values indicate tighter positioning relative to this contextual reference.
- Later outcomes come from all eligible recorded **primary-target C/I** rows in
  `cb_attribution_audit_2022.parquet`, not just rows with usable geometry. Use
  non-nullified plays and binary CB-specific `passDefensed` flags. Report any
  completed pass with a recorded PD flag as an inconsistency that stops preparation.
- Preserve unknown assignment identities and ambiguous shared responsibility;
  neither nearest receiver nor model proposals replace recorded assignments.
  Secondary-only targets are not inserted into these primary-outcome denominators.
- These two outcomes share the same non-INT primary-target denominator. They are
  different from the 2024/2025 provider's target/INT density definitions.

## Two planned comparisons

Calculate Pearson and Spearman across the same fixed CBs for:

1. Early adjusted separation versus **later PD per 100 non-INT primary targets**.
   Expected direction for useful positioning information: negative (tighter early
   positioning, more later recorded pass defenses).
2. Early adjusted separation versus **later completion percentage on non-INT
   primary targets**. Expected direction: positive (tighter early positioning,
   fewer later completions).

Neither outcome is a gold-standard coverage grade. A good CB can discourage
throws, defend different routes later, or allow an easy completion by design.
A PD flag does not label every CB-created incompletion. The outcomes are related,
share a denominator and cannot be counted as independent studies. Signs were
written in advance; retain results that disagree with these expectations.

## Uncertainty, limits and stopping point

First inspect eligibility, periods, original counts and both point comparisons.
Gavin runs the new correlations. Preparation computes no new outcome correlations
and never consults INT density to choose a score, cohort or specification.

After the point comparisons, use one fixed 1,000-draw positive Dirichlet game-weight
procedure, seed 42, separately in the 64 early and 72 late observed games. All CBs
in a game share its weight. Refit the early reference, recompute the early score
and later outcome ratios in each draw; retain original 68-CB membership and report
undefined draws. Report both correlation methods. No additional controls, cutoffs
or alternate score definitions are selected to obtain a desired sign.

This phase stops after the two comparisons and their conditional uncertainty are
documented. Classify the evidence as supportive, conflicting or inconclusive;
do not require a significance threshold to finish. Even supportive evidence leaves
coverage interpretation provisional; uncertain evidence does not justify a
claim that the INT thesis is proven. No final player ranking, causal QB-error
decomposition or automatic source-label correction follows from this exercise.

The existing geometric/movement-model final assignment test remains reserved.
This exercise uses already analyzed source assignments across weeks 1–9; it does
not score model proposals against reserved final-test labels. Film-based
responsibility validation and an attributed second tracking season remain beyond
what these data alone can establish. The completed outcome-proxy comparisons
are retained regardless of this result.
