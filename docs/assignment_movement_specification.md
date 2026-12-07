# One pre-throw movement candidate

Recorded December 6, 2026, before fitting or inspecting this candidate's validation
results. This is a supervised labeling model, not a model of CB quality or INTs.
It is one bounded candidate following the fixed geometric baselines.

## Common observations and timing

Use four position snapshots: a start snapshot and three pre-throw snapshots.
In 2022, start is the verified snap frame, and the final input proxy is one frame
before `pass_forward`. The other two snapshots are five and ten frames before
that final proxy, if not before the snap. In 2023 the corresponding proposed
markers are the first input frame and the last input frame minus 0/5/10 frames.
This is an explicit boundary approximation; source event equivalence and frame
cadence remain conditions to review, not facts inferred from good classification.

The prototype uses these snapshots rather than every trajectory point. Missing
earlier snapshots on quick passes remain missing. It uses no post-throw output,
ball landing coordinates, actual targeted status, INT/PD credit or player IDs as
predictors. Candidate routes use the same observable offensive-route pool as the
baseline. Multiple CBs may select the same receiver; there is no forced exclusive
matching across CBs.

Start-frame absence or missing final coordinates can make a labeled case
unusable. Report retention and exclusions by partition. Evaluate nearest baselines
again on the same retained cases and final input proxy, to distinguish model
changes from timing or sample changes. Grade distance error against the recorded
receiver's distance at this same proxy, not its later release-frame distance.

## Features fixed before fitting

- Log distances at start, ten frames before end, five frames before end, and end.
- Signed log changes in distance from mid-to-end and start-to-end.
- Forward-relative and absolute lateral gaps at start and end.
- Alignment of CB/receiver displacement directions over mid-to-end and start-to-end,
  with flags for whether movement direction is defined.
- Log relative displacement per frame over those two spans and receiver displacement
  per frame over mid-to-end.
- Receiver forward and absolute lateral progress from start to end.
- Receiver position buckets: WR, TE, RB, FB, QB, Other.

Forward-relative values use the direction of play. Numeric features are imputed
using development medians, with missing indicators, then standardized using
development means and scales. Feature preprocessing never uses validation/final
data. Features have separate coefficients for Man, Zone and Other; scheme alone
is constant within a receiver-choice case and cannot identify a receiver.
Remove columns with no within-case development variation. Unseen receiver-position
or scheme categories trigger explicit abstention, not an invented category effect.

## Model and fitting

For a CB-play case, rank candidate receivers using a conditional logistic choice
model (softmax): exp(linear score) divided by the sum across candidate receivers.
The training label is the recorded primary receiver, one per eligible CB-play.
Candidate ID is used only to identify the labeled row, never as a feature.

Fit on weeks 1–4 only. Minimize total conditional negative log likelihood plus
one-half times the squared coefficient norm (fixed L2 strength 1). Every labeled
CB-play contributes equally. Use L-BFGS-B with a fixed iteration budget of 600;
report optimizer convergence. There is no hyperparameter search or tuning to INT
correlations. Predicted receiver is the highest-scoring candidate; abstain on
ties or unsupported categorical contexts. Do not introduce a confidence cut to
improve conditional accuracy after seeing results.

## Evaluation and decision

Assess weeks 5–6 using the same primary/secondary agreement, target-label precision
and overall recall, retention, and separation-bias diagnostics as the baselines.
Evaluate particularly the 5–<10 and 10+ recorded-distance bands. Report conditional
log loss, multiclass Brier score, and top-probability calibration on validation
cases. Model probabilities are estimates of agreement with source labels, not
proven football responsibility or validated 2023 probabilities.

Use the existing 1,000 shared game-resampling draws for descriptive validation
bands, conditional on the fixed trained model. Those bands do not propagate all
training uncertainty or errors in the source charting. Keep weeks 7–9 reserved
for final assignment assessment after a candidate is selected. Do not read
final-test agreement, actual INT outcomes or a 2023 INT correlation to choose
features, regularization or an acceptance threshold.

If this candidate does not preserve wide-separation measurements adequately, do
not keep fitting models until the original thesis appears confirmed. Reassess
the scope of a 2023 extension. Selected plays, incomplete source assignment labels,
shared zone responsibility and timing assumptions remain relevant even if it
improves validation agreement.
