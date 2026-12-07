# Reproducibility

## Included artifacts

From the repository root:

```bash
python3 scripts/check_public_results.py
```

This standard-library check verifies exported hashes, analytical code fingerprints,
result identities, agreement between key results and the full ledger, and the seven
embedded notebook chart previews. It does not read source datasets or fit models.

For the locked environment and tests:

```bash
uv sync --locked --python 3.12
uv run --locked python scripts/run_checks.py
uv run --locked jupyter lab notebooks/15_complete_numerical_study.ipynb
```

The test runner uses synthetic fixtures and temporary files, then checks the
published artifacts. Ten source-data integration tests in `test_season_data.py`
are excluded in this mode, not reported as passed. CI runs the same command.
The results notebook needs only the included aggregate tables and figures.

The complete result ledger preserves all methods and sensitivities, while
`key_results.csv` is a selection for navigation. `chart_data.csv` records plotted
values and source rows. Original numerical source fingerprints are retained;
presentation-code fingerprints identify the current exporter.

## Full archived snapshot

The full workflow requires separately acquired raw data, staging and processed
checkpoints, frozen fitted models, source metadata, and the original hashed protocol
snapshots. These are not all distributed here. Historical planning documents and
workbooks have been removed from this presentation repository; the archived
full-data workspace retains them where source verification depends on their bytes.

From that complete workspace:

```bash
.venv/bin/python -u scripts/run_complete_study.py
```

This runs the full test suite, verifies the original source/checkpoint fingerprints,
checks saved predictions and weighted calculations, independently recalculates
principal results and rebuilds the aggregate tables and figures. It verifies saved
fits by default. It is not a one-command raw-data reproduction from this checkout.

With the same archived inputs, `--recompute-supported` refits the supported extensions
using their unchanged settings. It does not acquire missing inputs, reconstruct every
historical pilot checkpoint or tune the frozen assignment model. Changed source,
protocol or numerical implementation bytes invalidate the corresponding saved fit.

## Preparation entry points

| Task | Code |
|---|---|
| Season/provider snapshots | `scripts/build_data.py`, `scripts/collect_season.py`, `scripts/collect_context_data.py` |
| 2022 targeted tracking preparation | `notebooks/preparation/2022_tracking_preparation.ipynb` |
| Broader recorded assignments | `scripts/prepare_all_route_tracking.py` |
| 2024/2025 outcome periods | `scripts/prepare_coverage_replication_2024.py`, `scripts/prepare_coverage_periods_2025.py` |
| 2023 throw context | `scripts/prepare_interception_opportunities.py` |
| Original cohort point calculations | `notebooks/analysis/` (requires the full archived inputs) |
| Contextual and positioning extensions | `scripts/run_study.py` |
| Receiver context and target choice | `scripts/run_sample_extension.py` |
| Frozen assignment assessment | `scripts/assignment_final_validation.py` |
| Aggregate tables, notebook and figures | `scripts/study_release.py`, `scripts/study_figures.py` |

Source availability and terms are described in [data sources](data_sources.md).
A successful artifact check is not independent replication of the study from raw data.
