# Cornerback Paradox

**Does interception rate identify strong cornerback coverage?**

An exploratory NFL study comparing context-adjusted cornerback positioning with
interception production, targeting, pass defenses and completion outcomes.

In the samples examined, cornerbacks who allowed less separation relative to
matchup expectations did not show a clear tendency to produce higher interception
rates. The relationship was weak and uncertain; the available data do not establish
which mechanisms explain it. This is a study of coverage proxies, not a ranking
of the best cornerbacks.

Start with the [results notebook](notebooks/15_complete_numerical_study.ipynb).
Its seven charts are embedded for viewing without running Python. The
[figure PDF](reports/figures/numerical_study/study_overview.pdf) and
[key results](data/processed/numerical_study/key_results.csv) are also available separately.

![Interception associations with conditional uncertainty](reports/figures/numerical_study/INT_associations.png)

## Samples and findings

| Sample | Measurement and role |
|---|---|
| 2022, weeks 1–9 | Assigned CB–receiver distance at release, adjusted for route, scheme, receiver depth and receiver context |
| 2022 main / expanded cohorts | 94 / 119 CBs; the expanded cohort includes the original cohort |
| 2023 | Separate throw-context and receiver target-choice supplements; no validated assigned-CB separation replication |
| 2024 / 2025 | Separate completion-outcome proxies, with fixed 60 / 63 CB comparison cohorts |
| Assignment validation | Frozen method evaluated against recorded labels on 5,447 cases across 42 reserved 2022 games |

The main 2022 adjusted-separation–INT-rate correlation is **−0.047**, with a
conditional 95% interval of **[−0.199, 0.169]**. The expanded-cohort estimate is
**−0.027 [−0.145, 0.128]**. These intervals allow relationships in either direction.

Early adjusted separation has a negative association with later recorded pass-defense
rate, offering some support for its positioning interpretation. Later completion
percentage is less conclusive. Neither outcome validates a complete coverage grade.

The samples remain separate because the measures, attribution, denominators and
observation windows differ. Combining them would not simply increase the sample
for one common coverage measure. Repeated cohorts and alternative specifications
also do not count as independent replications.

## Run the checks

For artifact verification with the Python standard library:

```bash
python3 scripts/check_public_results.py
```

For tests and the notebook environment, install [uv](https://docs.astral.sh/uv/getting-started/installation/)
and run from the repository root:

```bash
uv sync --locked --python 3.12
uv run --locked python scripts/run_checks.py
uv run --locked jupyter lab notebooks/15_complete_numerical_study.ipynb
```

These commands verify the included code, aggregate results and charts without
source datasets. They do not reproduce the estimates from raw NFL/provider data.
The notebook runs using the included outputs. See [reproducibility](docs/reproducibility.md)
for the separate full-snapshot workflow.

## Contents

- `notebooks/15_complete_numerical_study.ipynb`: charts, key results and sample support.
- `data/processed/numerical_study/`: complete result ledger, chart values and verification records.
- `reports/figures/numerical_study/`: seven PNG/SVG figures and a combined PDF.
- `scripts/` and `tests/`: preparation, estimation, uncertainty and validation code.
- `notebooks/analysis/`: original point calculations requiring the archived data workspace.
- `docs/`: [methods](docs/methods.md), [sources](docs/data_sources.md) and [reproducibility](docs/reproducibility.md).

## Limits

Separation measures positioning at a particular moment, not every aspect of coverage.
Interceptions are sparse, and assignment labels and target selection limit attribution.
The assignment model agrees with recorded labels in 90.4% of cases overall, but only
37.5% in the recorded 10+ yard band, where mean absolute distance error is 5.91 yards.
That limits its use for an assigned-CB 2023 extension. Predictive models do not assign
causal CB or QB credit, and the results do not prove that coverage has no effect on
interceptions or establish why a relationship is weak.

## License and attribution

Original software and documentation use the [MIT license](LICENSE). Third-party
datasets and dependencies retain their own terms; see [third-party notices](THIRD_PARTY_NOTICES.md)
and [data sources](docs/data_sources.md). Raw datasets and model checkpoints are not included.
