# Geometric assignment baselines: development and validation results

December 6, 2026. These rules were fixed in the
[initial specification](assignment_validation_specification.md) before their
agreement results were inspected. No 2023 receiver–CB assignments or INT-rate
comparisons were created in this phase.

## Evaluation boundary

The reference is agreement with recorded 2022 primary receiver IDs, not proof of
exclusive or film-validated responsibility. There are 23,715 eligible defensive-CB
pass-participation records and 18,673 usable primary assignment labels. The larger
participation universe includes pass rushers and other records for which a primary
label may not be expected. Reported agreement is conditional on usable labels.

- Development: weeks 1–4, 64 games and 8,930 labeled CB-play records.
- Validation held out from development: weeks 5–6, 30 games and 4,293 labeled records.
- Reserved final assignment test: weeks 7–9, 42 games and 5,450 proposals.

The final games have appeared in the earlier coverage study, but their assignment-
rule agreement is not evaluated in this run. The reserved proposal file contains
no ground-truth receiver or correctness columns. Candidate-pool/coordinate checks
do not constitute inspecting final assignment accuracy.

Both baselines rank all observable offensive route candidates by distance to each
CB at the same release frame. The screened version requires proposed distance
at most five yards and a nearest-versus-second-nearest gap of at least two yards.
There were no nearest-distance ties in the development/validation records.

## Validation results

| Rule | Rows retained | Exact primary agreement | Primary-or-secondary agreement | Target-label precision | Target-label recall, all positives |
|---|---:|---:|---:|---:|---:|
| Nearest receiver | 100.0% | 88.0% | 89.1% | 94.4% | 75.5% |
| Nearest with distance/margin screen | 74.7% | 94.3% | 94.9% | 98.2% | 58.7% |

Exact primary agreement is measured among accepted proposals. Target-label
precision asks what fraction of inferred targeted CB records are recorded as
primary-or-secondary targeted assignments. Recall asks how many recorded targeted
positives are recovered, including failures caused by abstention. Unknown intended
receiver labels are excluded from target-label grading; they are not treated as
untargeted. These metrics refer to CB-assignment records, not unique offensive passes.

The 1,000-draw game-resampling 95% bands for exact primary agreement are
86.8–89.1% for nearest and 93.4–95.2% for the screen. The bands describe observed
game/source-label variation, not a guarantee of future 2023 accuracy. No errors
observed in a small subgroup cannot make unseen errors appear in this bootstrap.

| Validation scheme | Nearest primary agreement | Screened primary agreement | Screened retention |
|---|---:|---:|---:|
| Man | 93.5% | 97.3% | 83.5% |
| Zone | 84.7% | 92.1% | 69.3% |

Man is easier under these rules, but neither high conditional accuracy nor the
Man/Zone difference alone establishes a valid full-coverage measurement. Source
primary/secondary assignments can overlap, and the rules still miss targeted
records and systematically alter measured separation.

## The critical failure: large recorded separation

For the unscreened nearest rule on validation games:

| Recorded primary separation | Labeled records | Exact primary agreement | Mean proposed minus recorded distance |
|---|---:|---:|---:|
| 0–<2 yards | 1,741 | 99.7% | −0.001 yards |
| 2–<5 yards | 1,557 | 94.1% | −0.081 yards |
| 5–<10 yards | 820 | 67.0% | −0.933 yards |
| 10+ yards | 175 | 14.9% | −7.465 yards |

The assigned receiver is in the candidate pool, so nearest distance can never
exceed recorded-primary distance. When the rule picks another receiver it
therefore systematically understates primary separation. Across all accepted
validation rows, the average error is −0.512 yards for nearest and −0.387 for
the screen. Average errors conceal much larger errors at the wide-separation tail.

The screen is not a cure. If it accepts a proposed distance of at most five yards
when the recorded primary distance exceeds five, the proposed receiver necessarily
differs from the primary. It retained 112 records in the 5–<10 band and 48 in the
10+ band; none were exact primary matches. Their average errors were −4.275 and
−14.656 yards respectively. Other wide-separation rows are dropped entirely.

Thus, high aggregate agreement partly reflects easy tight-positioning cases.
Turning these rules into a full assigned-coverage score could hide the large
separation situations the thesis needs to retain. Large separation is not itself
proof of a blown assignment; this diagnostic concerns preservation of the source-
attributed measurement, not causal blame.

## Decision and bounded next candidate

Do not transfer nearest matching to 2023 and present it as recorded responsibility
or use it unqualified to manufacture CB-target denominators. A clearly labeled
proximity sensitivity measure is a different estimand and would need its own
validation and interpretation. No direct full-season replication is established.

The next bounded candidate is pre-throw movement matching: assess whom the CB
was following over a short sequence rather than only who happened to be closest
at one instant. Its features must be observable in both editions and cannot use
actual INT outcomes, identities as predictors, or ball landing coordinates. Record
the specification before fitting, use development games for fitting, and compare
on the existing validation games. Reserve weeks 7–9 for a final assessment of a
selected candidate. Evaluate distance bias and target-label recovery as well as
headline agreement. Do not keep changing methods to obtain a desired INT correlation.

Even that candidate could remain inadequate. The possible outcomes are a qualified,
validated approximate extension or an explicitly narrower 2023 analysis, rather
than inventing charted responsibility the source does not provide. Phase alignment,
selected plays and selected post-throw defenders remain separate requirements.

## Reproduce and inspect

```bash
uv run --locked python scripts/validate_assignment_rules.py
```

- [Rule metrics and conditional bands](../data/staging/assignment_validation_2022/rule_metrics.csv)
- [Errors by recorded separation](../data/staging/assignment_validation_2022/error_by_recorded_separation.csv)
- [Source label coverage](../data/staging/assignment_validation_2022/source_label_coverage.csv)
- [Development/validation predictions](../data/staging/assignment_validation_2022/dev_validation_predictions.parquet)
- [Reserved final proposals](../data/staging/assignment_validation_2022/reserved_final_proposals.parquet)
- [Run metadata](../data/staging/assignment_validation_2022/summary.json)
- [Assignment validation notebook](../notebooks/05_assignment_validation.ipynb)

No coverage model, target-attribution correction, 2023 INT correlation or marketing
conclusion is fitted by this diagnostic. The original 2022 pilot and broader
coverage reference remain unchanged.
