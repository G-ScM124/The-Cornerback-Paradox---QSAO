# Cornerback Paradox

**Does interception rate identify strong cornerback coverage?**

An exploratory quantitative NFL study comparing context-adjusted positioning
with interception production, targeting, pass defenses and completion outcomes.
The feasible analysis code is complete. Interpretation and publication review
remain in progress; this is not a final ranking of coverage ability.

Start with [Notebook 15](notebooks/15_complete_numerical_study.ipynb), which opens
with seven charts and then the detailed results. The [figure PDF](reports/figures/numerical_study/study_overview.pdf)
and [key numerical results](data/processed/numerical_study/key_results.csv)
are available without starting Python.

![Interception associations with conditional uncertainty](reports/figures/numerical_study/INT_associations.png)

## Study scope

| Branch | Data and role |
|---|---|
| 2022 weeks 1–9 | Recorded CB assignments and tracking; receiver/route/scheme/depth-adjusted separation |
| 2022 expanded cohort | 119 coverage-qualified CBs, including the original 94; 53 assigned CB INTs |
| 2023 | Separate throw-context and receiver target-choice supplements; no validated assigned-CB separation replication |
| 2024 and 2025 | Separate early/late completion-outcome proxies; fixed 60- and 63-CB comparison cohorts |
| Assignment validation | Frozen method checked against recorded labels on 5,447 cases across 42 reserved 2022 games |

The original 2022 positioning–INT correlation is −0.047, with a conditional
95% interval of [−0.199, 0.169]. The expanded-cohort estimate is −0.027
[−0.145, 0.128]. These imprecise associations do not establish a universal
relationship or its absence. Coverage proxies, credited CB interceptions and
all-defender throw outcomes remain distinct.

The assignment model's 90.4% overall agreement falls to 37.5% in the recorded
10+ yard band, with 5.91 yards mean absolute distance error. That result limits
its use for an assigned-CB 2023 extension. Film review is outside this study.
Predictive models and residuals do not establish causal CB or QB credit.

## Use a fresh public checkout

The public handoff includes original code, aggregate results and current figures.
It excludes raw datasets and computational checkpoints.

To verify the published artifacts using the Python standard library:

```bash
python3 scripts/check_public_results.py
```

For the tests and notebook environment, install [uv](https://docs.astral.sh/uv/getting-started/installation/),
then run these commands from the project root. They work in Bash or fish:

```bash
uv sync --locked --python 3.12
uv run --locked python scripts/run_checks.py
uv run --locked jupyter lab notebooks/15_complete_numerical_study.ipynb
```

`run_checks.py` runs tests with synthetic fixtures and temporary files, then
verifies published hashes, result identities, analytical code and notebook
charts. Ten integration tests needing frozen 2025 source files are excluded
from this public-checkout mode. CI uses the same command.

Notebook 15 can run from the included results alone. Other notebooks document
earlier phases and usually require the local data workspace. The public handoff
clears historical notebook outputs while preserving their code and the local originals.

## Full local snapshot workflow

With the separately acquired source and checkpoint files already present:

```bash
.venv/bin/python -u scripts/run_complete_study.py
```

This runs the complete test suite, checks original input/output fingerprints,
independently recalculates principal results and rebuilds the numerical package
and figures. It verifies saved fits by default. `--recompute-supported` refits
supported extensions with unchanged settings; it does not acquire missing
inputs or recreate every historical pilot checkpoint.

The [reproduction guide](docs/reproducibility.md) distinguishes public artifact
verification, local snapshot verification and refitting. It also points to the
source acquisition and historical preparation paths. A successful public check
does not mean the underlying study has been independently replicated from raw data.

## Code and documentation

- `scripts/`: preparation, estimation, uncertainty, validation, plotting and release code.
- `tests/`: numerical, leakage, denominator, source-integrity and failure checks.
- `notebooks/15_complete_numerical_study.ipynb`: current visual and numerical entry point.
- `data/processed/numerical_study/`: aggregate results, manifests and chart source values.
- `reports/figures/numerical_study/`: seven PNG/SVG figures and a seven-page PDF.
- `docs/`: specifications, historical checkpoints and current reproduction instructions.

See the [notebook guide](docs/notebook_guide.md) for the phase map and
[publication checklist](docs/publication_readiness.md) for the remaining handoff steps.
The [GitHub upload guide](docs/github_upload_guide.md) gives the exact first-upload
steps, repository settings and commands for fish/Linux.
Older result/specification documents are dated checkpoints; the current
aggregate manifest and Notebook 15 take precedence for completion status.

## License and source attribution

Original software and documentation use the [MIT license](LICENSE), pending the
owner's final publication review. Third-party datasets and dependencies retain
their own terms. See [third-party notices](THIRD_PARTY_NOTICES.md) and
[data acquisition](docs/data_acquisition.md). No publishing or messaging action
is performed by these commands.
