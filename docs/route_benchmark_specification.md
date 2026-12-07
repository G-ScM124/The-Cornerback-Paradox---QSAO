# Broader-route reference: initial specification

Recorded December 6, 2026, before inspecting the revised INT correlations or
selecting a preferred period-consistency result. This is a candidate positioning
reference to evaluate, not an assertion that a stable CB-ability metric has been found.

## Inputs and scope

Use the newly prepared explicit 2022 primary assignments with usable geometry,
known running-route context, consistent teams and C/I outcomes. Require the assigned
receiver's own measured route depth. Eight otherwise usable observations lack this
context: retain them in the preparation table and exclude them explicitly from this
first reference, leaving 18,215 observations. Unknown target status remains eligible
when these coverage measurements are available; it is not recoded as untargeted.

This reference uses C/I records only in both fitting and scoring. The original
pilot fitted its reference geometry on C/I/IN while scoring CBs on C/I only. The
change must remain explicit when comparing versions; do not describe every change
as solely the effect of including untargeted routes.

## Fixed candidate reference

1. For each evaluated CB, exclude all their observations from both stages.
2. Fit additive OLS in separation yards using assigned receiver route category,
   Man/Zone/Other scheme, and assigned receiver depth bands: below zero, 0–<10,
   10–<20 and 20+ yards relative to the snap-ball position along direction of play.
3. Add the other-CB assigned-receiver-by-scheme residual sum divided by their
   record count plus 10, pooling sparse receiver corrections toward zero.
4. Define a row residual as observed minus reference separation. Average residuals
   equally across the chosen recorded assignments for a CB. Lower means tighter
   positioning relative to the reference.

The route is the assigned receiver's route, not necessarily the targeted receiver's.
Do not use actual throw `passLength` to stand in for an untargeted player's depth.
Do not include targeted status, actual INT/PD credit, or ball landing coordinates
as predictors. Throw timing is retained in preparation but omitted from the first
candidate: coverage can affect it. Actual receiver depth is also realized context;
conditioning on it defines a positioning comparison, not a total causal CB effect.

Report unsupported context rows and negative linear predictions without silently
substituting effects, clipping predictions or removing difficult observations.
Source responsibility still may be shared, particularly in zone. A single listed
primary assignment is not proof of exclusive responsibility.

## First evaluation, before revisiting interception outcomes

Inspect reference diagnostics and contextual residual summaries. Near-zero average
residuals within modeled categories are a specification check, not skill validation.

Refit the same specification independently within weeks 1–4 and weeks 5–9. For a
controlled comparison, calculate targeted-only and broader-assignment CB averages
using the **same new reference** within a period. Hold the CB cohort fixed to
original pilot members with at least ten usable targeted measurements in each
period; determine this cohort from measurement counts before examining scores.
Report counts after the own-depth requirement rather than assuming exactly the
original 68 remain. This comparison helps distinguish the effect of which rows
are averaged from other changes in the reference specification.

Also report broader-assignment support for the original 94 CBs and the full source
pool. Additional inclusion thresholds are sensitivity checks, not candidates to
select because one yields the desired INT association or strongest consistency.

Any improved consistency could reflect more observations as well as the broader
coverage sample. It is not proof of persistent ability or causal target avoidance.
If the reference remains unstable, document that limitation and reassess rather
than continue adjusting it until a preferred result appears. Interception analyses
and uncertainty for a revised score are subsequent work; pilot intervals cannot
be reused for the revised score.
