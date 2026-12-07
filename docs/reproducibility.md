# Reproduction modes

## Public artifact verification

`python3 scripts/check_public_results.py` needs only the Python standard library
and files included in the public handoff. It checks exported artifact hashes,
recorded analytical code, ledger identities and the seven embedded chart previews.
It does not read or verify the original NFL/provider data and does not fit models.

`uv run --locked python scripts/run_checks.py` adds the tests whose inputs are
synthetic fixtures or temporary files. The ten tests in `test_season_data.py`
use archived source records and are deliberately excluded in this mode. They are
not silently marked as passed. The output reports the test count and mode.

The public notebook reads only the included aggregate CSV/JSON files and chart
images. Its image previews are also embedded for viewing without a running kernel.

## Full local snapshot verification

Run `.venv/bin/python -u scripts/run_complete_study.py` from the existing project
workspace with the source data and saved checkpoints present. This includes all
tests, original source fingerprints, weighted-calculation checks, independent
recalculations, and the full numerical/figure export.

Inputs include `data/raw/`, `data/staging/`, the earlier processed analysis
checkpoints, and the frozen assignment model. The public repository intentionally
does not contain these. Adding raw files to Git is not the setup procedure.

Original fingerprints are retained. If an input, specification or numerical
implementation changes, the workflow reports a mismatch rather than silently
accepting an old fit. The final assignment candidate and protocol remain frozen.

## Refitting and source preparation

`scripts/run_complete_study.py --recompute-supported` runs the existing
`run_study.py` and `run_sample_extension.py` extensions with their unchanged
settings before assembling results. This can be expensive. It requires the
earlier source/preparation checkpoints; it is not a one-command raw-data downloader.

Earlier phases retain their original entry points:

| Phase | Entry point |
|---|---|
| Provider source routes and identifiers | [Data acquisition](data_acquisition.md), [data provenance](data_provenance.md) |
| Historical season source building | `scripts/build_data.py`, `scripts/collect_season.py` |
| 2022 raw tracking and targeted pilot | `notebooks/preparation/2022_tracking_preparation.ipynb`, Notebook 03 |
| Broader recorded assignments | `scripts/prepare_all_route_tracking.py`, Notebook 04 |
| Early/later outcome proxies | `scripts/prepare_coverage_periods_2025.py`, `scripts/prepare_coverage_replication_2024.py` |
| 2023 throw-context supplement | `scripts/prepare_interception_opportunities.py`, Notebook 07 |
| Supported contextual and positioning extensions | `scripts/run_study.py`, Notebook 10 |
| Receiver context and target choice | `scripts/run_sample_extension.py`, Notebook 12 |
| Quantitative final assignment assessment | `scripts/run_quantitative_assignment.py`, Notebook 14 |

Historical source acquisition can depend on provider availability and terms.
Competition edition names are not NFL season labels. A new source copy is not
assumed to be byte-identical to the archived snapshot. Acquisition/preparation
documents retain source-era details rather than claiming current source access.

## Environment and CI

Python 3.12 is the checked runtime. `pyproject.toml` and `uv.lock` define the locked
environment; `environment.yml` is a legacy convenience file, not an equivalent
locked installation. CI runs the public-checkout tests on Ubuntu using the lock.
Its first hosted run still needs to be observed after the owner publishes a repo.

The isolated public-copy check uses the already installed locked environment
while withholding raw and staging data. It validates checkout portability, not
a new network installation or independent raw-data replication.
