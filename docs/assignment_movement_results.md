# Pre-throw movement candidate: development and validation

December 6, 2026. This is a receiver-labeling diagnostic, not another test of the
INT thesis. The [specification](assignment_movement_specification.md) was recorded
before fitting or inspecting validation results. One candidate was fitted; no
hyperparameter search or post-result confidence threshold was used.

## Inputs, sample and fit

Four snapshots represent snap/start, ten and five frames before the final snapshot,
and one frame before the verified 2022 `pass_forward` event. Earlier-than-snap
snapshots remain missing. This timing is a proposed approximation to the 2023
input window, not established source-event equivalence. Positions are not
interpolated. The receiver pool includes offensive route runners or the source
targeted receiver, as in the baseline. Roles available in 2023 would need their
own eligibility check before transfer.

All 8,930 development cases are retained. Validation retains 4,288 of 4,293 cases;
five lack the required snap boundary. The reserved final partition has 5,447 of
5,450 cases with usable boundaries. Final-test accuracy, correctness and target
recovery were not evaluated. Final-label identities and distances were not exported
to the model's labels file. Candidate-pool presence checks do not grade proposals.

The conditional logistic choice model uses relative geometry, movement and
receiver position, with separate Man/Zone/Other coefficient blocks. Development
data alone supply medians, scales, categories and within-case feature support.
Removing columns with no within-case variation leaves 63 coefficients. There
is no identity, actual target status, INT/PD outcome or ball landing predictor.
The source primary identity supplies only the training label. Multiple CBs can
select the same receiver; no exclusive one-to-one assignment is imposed.

L2 strength is fixed at 1 on total case log loss. L-BFGS-B converged by relative
objective reduction in 200 iterations, within its 600-iteration budget; maximum
absolute objective gradient was 0.002851. There were no validation ties or
unsupported categorical cases requiring abstention. The reported probabilities
concern source-label agreement, not proven football responsibility.

## Same-sample validation comparison

All methods below use the same 4,288 cases and pre-throw endpoint. Do not compare
these values directly with notebook 05's later release-frame baselines as though
only the algorithm changed.

| Method | Retention | Primary agreement | Target precision | Target recall, all positives | Mean distance error (yards) |
|---|---:|---:|---:|---:|---:|
| Nearest receiver | 100.0% | 87.5% | 93.9% | 74.8% | −0.532 |
| Nearest with fixed distance/margin screen | 73.7% | 94.0% | 97.5% | 57.9% | −0.410 |
| Movement choice | 100.0% | 91.5% | 96.6% | 83.1% | −0.332 |

The screen retains 3,159 records. Target grading uses recorded primary-or-secondary
targeting only where intended receiver identity is known. Unknown targets are not
recoded as untargeted. These are assignment records, not unique passes.

The movement rule has higher observed exact agreement and target recovery than
unscreened nearest matching on this validation partition. Its 1,000-draw game-
resampling 95% band for primary agreement is 90.6–92.4%, conditional on the trained
model and observed labels. These bands do not refit the model, capture all training
uncertainty or validate the source charting. No paired difference interval was
computed, so the tables report observed improvements rather than a new significance
claim about their difference.

## Distance-tail performance remains inadequate

| Recorded primary distance | Cases | Nearest agreement | Movement agreement | Nearest mean error | Movement mean error |
|---|---:|---:|---:|---:|---:|
| 0–<2 yards | 1,706 | 99.7% | 99.8% | −0.002 | +0.007 |
| 2–<5 yards | 1,550 | 93.5% | 95.8% | −0.090 | +0.007 |
| 5–<10 yards | 847 | 67.5% | 78.6% | −0.923 | −0.448 |
| 10+ yards | 185 | 15.1% | 38.4% | −7.323 | −5.765 |

Distance error is proposed minus recorded-primary distance at the same pre-throw
endpoint. Unlike nearest, movement may choose a farther receiver, so positive and
negative errors can cancel. As an additional descriptive diagnostic after the fit,
absolute and squared errors were saved; they do not change model selection rules.
Overall movement MAE is 0.448 yards and RMSE 2.286 yards, versus nearest 0.532
and 2.367. In the 10+ band, movement MAE is 6.171 yards and RMSE 10.112 yards.
The smaller signed bias is therefore not evidence of accurate large-distance
measurement. The screen still accepts wrong primary matches in its wide-distance
bands, as its fixed proposed-distance ceiling implies.

Movement agreement is 98.3% in Man and 87.7% in Zone. However, even Man's 10+
band has only 17 records, 58.8% primary agreement and mean error −4.279 yards.
A high aggregate Man result does not automatically validate a Man-only extension.
Large recorded separation is not proof of a blown assignment or poor CB play;
the issue is preservation of the source-attributed measurement.

### Validation Man/10+ case-review preparation

All 17 cases, including the ten primary agreements, are saved in
`validation_man_wide_case_review.csv`. The seven primary disagreements span six
unique plays and are also saved separately, ordered by absolute distance error.
One disagreement (Bradley Roby) selects his recorded secondary receiver, Tyler
Lockett. This is a primary-label disagreement but not a disagreement with both
recorded responsibility labels. It still changes primary-distance measurement
by −14.441 yards, so secondary agreement does not make that measurement equivalent.

The largest discrepancy is Essang Bassey: the recorded primary is Jelani Woods
at 31.790 yards, while the proposal is Parris Campbell at 2.047 yards. Its model
top probability is 99.90%. This demonstrates that high predicted confidence does
not guarantee preservation of the recorded primary label or its distance. Two
of the seven discrepancies come from the same play; they are not seven independent
plays. No source label has been corrected or declared wrong, and these tracking
diagnostics alone cannot adjudicate responsibility without additional evidence.

Recreate this review with `uv run --locked python scripts/prepare_assignment_case_review.py`.
It reads only saved validation predictions and the source-era player reference;
it neither refits the model nor scores final-test games. The next review should
compare the recorded primary, recorded secondary and model proposal in context,
keeping unresolved cases unresolved. Excluding high recorded-distance cases would
change the estimand and would require unavailable truth labels when applied to 2023.

The [complete seven-case plot packet](assignment_case_review_2022.md) now includes
every synchronized pre-throw frame for each case, with extracted tracking, distance
CSVs and metadata. Bassey's path stays near Campbell's while the source primary,
Woods, moves away laterally; the source also assigns Woods to K'Waun Williams.
This raises an unresolved source-label/interpretation question, not a verified
correction. Source agreement and true assignment accuracy must remain distinct.

## Probability diagnostics

Validation conditional multiclass log loss is 0.253975 and multiclass Brier score
is 0.127459. The latter sums squared receiver-choice errors within each case, then
averages cases; it is not the earlier binary INT Brier score. Fixed top-probability
bins were 0–0.5, 0.5–0.7, 0.7–0.85, 0.85–0.95 and 0.95–1. In the highest bin,
2,768 validation cases have mean confidence 98.9% and exact primary agreement
98.8%. This is a descriptive check against the 2022 labels, not evidence of 2023
calibration or a reason to impose a new confidence screen after the fact.

## Decision and remaining work

The movement candidate helps, but does not support treating inferred all-scheme
2023 assignments as equivalent to recorded 2022 responsibility. Wide-distance
measurement bias remains substantial. Do not consume the reserved final test to
declare this full-coverage method successful, or keep tuning to the validation
partition until the intended INT result appears.

The next analytical decision is scope: investigate whether a defensible restricted
measurement can be specified, or use a clearly labeled proximity analysis with a
different estimand. A Man-only proposal would still require an explicit eligibility
rule, review of its distance tail, timing transfer and a reserved final assessment;
it has not been selected or validated by this run. No new 2023 CB-target denominators,
coverage rankings, INT correlations or causal conclusions are created here.

## Inspect and reproduce

- [Notebook 06](../notebooks/06_assignment_movement.ipynb): sample, comparison,
  distance-tail errors, absolute errors, calibration and analysis prompts.
- `scripts/prepare_assignment_movements.py`: one raw scan into a reusable four-
  snapshot cache, feature preparation, label separation and retention audit.
- `scripts/assignment_movement_model.py`: development-only preprocessing and fit,
  validation scoring and the unchanged geometric baselines at the same endpoint.
- `data/staging/assignment_movement_2022/`: features, development/validation labels,
  predictions, metrics, calibration, coefficient/preprocessing JSON and source hashes.

```bash
uv run --locked python scripts/prepare_assignment_movements.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 uv run --locked python scripts/assignment_movement_model.py
uv run --locked python -m unittest discover -s tests
```

Raw tracking cache validity uses file size/mtime plus hashes of the small boundary
caches; this is not a new byte hash of the eight-gigabyte raw tracking source.
Outputs record input and model/specification hashes. Original coverage and INT
checkpoints and notebooks 01–05 were not changed by this phase. Default behavior
of the geometric evaluator remains unchanged; optional distance columns and rules
allow this comparison. Notebook 06 was executed in a fresh Python/IPython process;
a full Jupyter client launch was not tested in the sandbox.
