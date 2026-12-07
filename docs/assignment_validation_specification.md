# Assignment approximation: initial validation specification

Recorded December 6, 2026, before inspecting these rules' agreement results.
This is a source-attribution validation task, not a new test of the INT thesis.

## Question and data boundary

Can an observable geometric rule recover the source's recorded primary receiver
for a CB, well enough to support a clearly qualified 2023 extension?

The reference labels are the explicit 2022 primary receiver IDs, evaluated where
source teams, route context and synchronized release geometry pass preparation
checks. These source assignments can be shared or subjective, especially in zone;
agreement is not a film-validated causal ground truth. Report the larger defensive
CB pass-participation universe and the fraction with usable labels, so conditional
performance is not presented as performance on every coverage opportunity.

No 2023 responsible CB labels exist in the downloaded files. Its last input frame
is not independently verified as the exact same instant as 2022 `pass_forward`.
This first evaluation is at the 2022 release frame; phase comparability remains
an additional requirement before transferring a rule.

## Observable rules fixed before evaluation

The candidate receiver pool consists of offensive players on that play with a
recorded running-route flag or targeted-receiver flag and finite release coordinates.
The corresponding 2023 observable roles are Other Route Runner and Targeted Receiver;
their eligibility equivalence still needs to remain explicit. Names, receiver/CB
IDs, INT/PD credits, ball landing location and intended-target status do not enter
the geometric ranking. Actual target status is used only to grade target labels.

1. **Nearest receiver:** propose the receiver closest to each CB at release. Abstain
   on a tied smallest distance rather than break a tie by player ID.
2. **Nearest with distance/margin screen:** additionally require distance at most
   five yards and at least a two-yard gap between the nearest and second-nearest
   receiver. With fewer than two candidates, this screened rule abstains.

These are diagnostic baselines with fixed, untuned thresholds. Multiple CBs may
propose the same receiver; there is no forced one-to-one matching. The screened
rule deliberately selects clearer geometric situations, so high conditional
accuracy would not establish a valid full-coverage sample. It can omit the loose
coverage situations central to the original question.

## Game partitions

- Development: weeks 1–4 (64 games).
- Validation held out from development: weeks 5–6 (30 games).
- Final assignment test reserved: weeks 7–9 (42 games).

Initial baseline reports use development and validation only. Do not report or
inspect final-test agreement in this run. A later model/rule can be developed
using the first two partitions, then evaluated once on the reserved final games.
No random player-row split is used. This evaluates new games, not necessarily
unseen players or an unseen season. The final games have appeared in earlier
coverage research; their assignment-rule agreement is reserved for this task.

## Required diagnostics

Report by partition and Man/Zone/Other, plus all schemes:

- Acceptance share among the usable source-labeled rows, including abstentions.
- Exact primary receiver ID agreement among accepted predictions.
- Agreement with either recorded primary or secondary receiver, shown separately.
- Precision of inferred targeted labels against recorded primary-or-secondary
  targeting, where the intended receiver is known.
- Recall against **all** recorded targeted positives in that evaluation group,
  counting abstentions as not recovered. Also show recall conditional on acceptance.
- Mean proposed distance minus recorded-primary distance, and errors by recorded
  separation bands below 2, 2–<5, 5–<10 and 10+ yards.

The last diagnostic is important: a nearest-receiver rule can systematically
understate distance when it chooses the wrong receiver, which would bias the
coverage proxy. Label agreement alone does not establish valid coverage scores.

Use 1,000 game resamples with replacement and seed 42 for descriptive 95% percentile
bands, sharing the game draws between rules in each partition. Report undefined
ratio draws rather than manufacturing a value. These are conditional diagnostics
on observed games/source labels, not guarantees of 2023 accuracy. Do not infer
significance of a rule difference simply from separate interval endpoints.

No automatic passing threshold or assignment claim is implied. Inspect errors,
coverage loss, scheme differences and distance bias before deciding on a next
method. No 2023 CB-target denominator, CB quality ranking or INT correlation is
created by this validation step.
