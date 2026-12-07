# Broader positioning measure: completed bounded validation

Gavin ran the two fixed comparisons in notebook 09. The uncertainty calculation
refits the early reference and reproduces his results without changing the score
or cohort. This closes the planned numerical validation exercise. The evidence
is **supportive through later PD credit and inconclusive through later completion
percentage**, conditional on this exploratory design and observed source support.

## Definitions and counts

The unchanged 68-CB period cohort has at least ten measured primary-target C/I
assignments in each of weeks 1–4 and 5–9. The early score averages adjusted
release separation over all usable recorded early primary assignments, including
untargeted and unknown-target-status assignments. Lower means tighter than the
leave-CB-out route/scheme/own-depth/receiver reference. It is a positioning proxy,
not a verified overall CB grade.

The early reference has 8,690 assignments from 150 CBs across 64 games; 5,696
assignments belong to the cohort. Later outcomes contain 1,306 recorded primary-
target C/I records across 72 games, with 126 CB PD credits and 786 completions.
Twelve CBs have no later PD credits. Eligible later records without geometry
remain in the denominators. INT plays are excluded; secondary-only assignments
are not added. Both outcomes share a denominator and are not independent studies.

## Results and conditional uncertainty

| Early adjusted separation versus later outcome | Expected direction | Pearson [conditional 95% band] | Spearman [conditional 95% band] |
|---|---|---:|---:|
| PD per 100 non-INT primary targets | Negative | −0.2306 [−0.3204, −0.0067] | −0.2479 [−0.3061, −0.0297] |
| Completion percentage on non-INT primary targets | Positive | 0.1566 [−0.0650, 0.2655] | 0.1236 [−0.0782, 0.2561] |

CBs with tighter early adjusted positioning tended to record more later pass
defenses per eligible target. Both conditional bands are below zero. This supplies
some support for the score carrying information about later recorded disruption.
The association is modest and the Pearson upper endpoint is close to zero.
Neither band accounts for source assignment error or proves causal coverage ability.

The completion association is positive as expected, but both bands include zero.
It remains inconclusive. Retain it alongside the PD result; no controls are added
to make it clearer. No formal contrast between the outcome correlations is reported.

Together with existing positive period consistency, this supports retaining the
score as a **provisional context-adjusted positioning measure**. It does not make
it a complete measure of the best CBs or establish second-season generalization.
PD flags omit uncredited disruption, completion outcomes depend on QB/WR/route/
scheme, and target selection can omit successful coverage. Source primary
responsibility may be shared or ambiguous. Independent film validation is absent.

This does not prove that INT rate is unrelated to coverage or mostly caused by
QB mistakes. The earlier INT comparison and uncertainty remain unchanged. These
validation comparisons use a different cohort, outcome scope and timing; raw
coefficient comparisons cannot establish that PD is definitively more related
to coverage than INT rate. No such paired difference test is claimed.

## Fixed procedure and verification

Use 1,000 positive Dirichlet(1) game-weight draws, seed 42, independently across
the 64 early and 72 late games. All CBs in a game share its weight and both
comparisons share each draw. Period weights sum to the original game count.
Each draw refits the early leave-CB-out regression and receiver correction,
recomputes early scores and later ratios, and calculates both correlations with
equal CB weights. Membership is fixed; later outcomes never fit the early reference.

All four statistics have 1,000 valid draws and zero undefined draws. The original
reference has zero negative predictions. Ten draws contain negative predictions,
with at most two rows in a draw. These are retained without clipping or deletion.
Conditional bands do not resolve cross-game dependence, role, opponent mix,
selection or source errors.

The optimized computation matches explicit leave-CB-out weighted OLS and receiver
correction under nonuniform weights on the actual data (verification seed 810).
Tests also check explicit later weighted counts, correlation methods, shared game
weights, independent period draws, reproducibility and invalid/overlapping input
rejection. All 54 tests pass. Existing notebooks and prior numerical outputs remain intact.

## Analyst checkpoint and phase endpoint

Add a **new code cell at the bottom of notebook 09**:

```python
validation_uncertainty = pd.read_csv(
    PROCESSED / "cb_coverage_validation_uncertainty_2022.csv"
)
display(validation_uncertainty.round(4))
```

Read both outcomes together. The numerical phase ends here regardless of whether
either band excludes zero. Retain the positioning candidate provisionally and
carry its limitations into the research synthesis. There is no new candidate
search, cutoff change, INT-based score selection or automatic source relabeling.

Next assemble a final research synthesis for the completed exploratory scope:
what the positioning analysis, separate 2024/2025 comparisons and 2023 throw-level
context jointly support. Unresolved film responsibility, a second attributed
tracking season and causal QB-error decomposition remain future-work limits,
not assumed findings. The assignment-model reserved final test remains unscored.

## Reproduction

```bash
uv run --locked python scripts/coverage_validation_uncertainty_2022.py
```

Source/code/specification/output hashes are in
`data/processed/cb_coverage_validation_uncertainty_2022_metadata.json`. Reported
statistics are in `cb_coverage_validation_uncertainty_2022.csv`; every draw is in
`cb_coverage_validation_draws_2022.parquet`. The
[fixed specification](coverage_validation_2022_specification.md) predates the new
point comparisons. The [measurement review](coverage_measurement_review.md)
records why this existing candidate was selected for validation.
