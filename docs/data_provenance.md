# Cornerback Paradox — Data Provenance and Preparation

## Frozen baseline scope

- **Season:** 2025 NFL regular season
- **Observation units:** Player-game and player-season
- **Cornerback classification:** Weekly roster `depth_chart_position == "CB"`
- **Player identifier:** Pro Football Reference player ID (`pfr_player_id`)

## Archived data sources

1. **PFR advanced defensive statistics:** `data/snapshots/defense_2025.parquet`, originally collected using `nflreadpy.load_pfr_advstats`.
2. **NFL weekly rosters:** `data/raw/weekly_rosters_2025.parquet`.
3. **NFL snap counts:** `data/raw/snap_counts_2025.parquet`.
4. **NFL player reference directory:** `data/raw/players_reference.parquet`.

The raw-source manifest records collection metadata, package version, dimensions and SHA-256 checksums for sources 2–4. The original PFR defensive snapshot is retained separately; its original retrieval metadata are not fully recorded in that manifest.

## Dataset construction

1. Filter PFR defensive statistics to regular-season observations.
2. Join weekly roster information using player ID, team and week.
3. Select records with verified weekly CB depth-chart position.
4. Join defensive snap counts using game ID, player ID and team.
5. Preserve original snap counts and apply documented, record-specific corrections.
6. Aggregate observed counting statistics into player-season totals.
7. Preserve missingness counts for incomplete statistics.
8. Validate identifiers, record counts, joins and aggregate reconciliation.

## Documented snap-count corrections

| Player | Game | Source value | Corrected value |
|---|---|---:|---:|
| Jack Jones | 2025_01_MIA_IND | 0 | 73 |
| Sauce Gardner | 2025_10_ATL_IND | Missing | 63 |

Original values, correction indicators and supporting source references are retained in the cleaned player-game dataset and pipeline code.

## Missing-data conventions

The verified cornerback game dataset contains 171 records with missing yards allowed. The same number of records have missing receiving touchdowns allowed, completed air yards and yards after catch.

Missing observations are not automatically replaced with zero.

Season totals for incomplete statistics represent **sums of observed values**, not necessarily complete season totals. Companion missing-game counts identify incomplete source coverage.

## Final processed files

- `data/processed/cb_game_2025.parquet`: 1,812 player-game records, 42 columns.
- `data/processed/cb_season_2025.parquet`: 203 player-season records, 26 columns.

The season table contains aggregated counts, identifiers and data-quality bookkeeping. It does not contain performance rankings, confidence intervals or statistical model results.

## Reproducibility

Run from the project root:

```bash
uv sync --locked
uv run python scripts/build_data.py
```

The workflow reconstructs intermediate datasets from archived inputs, applies documented corrections, aggregates the final records and compares candidate outputs against the validated processed datasets.

Reconstructed candidates are written to `data/staging/`. Existing authoritative processed datasets are not overwritten.

## Limitations

- The dataset depends on the coverage and recording conventions of its upstream sources.
- Weekly depth-chart CB classification may omit players with missing or inconsistent roster information.
- Defensive snaps are playing-time observations, not direct counts of coverage assignments.
- Incomplete yardage statistics must not be interpreted as complete season totals.
- Successful reproduction verifies consistency with archived inputs; it does not establish that upstream source records are free from errors.

## Coverage audit

The archived 2025 regular-season defensive source and snap-count source each contain 272 distinct games.
The verified CB sample contains observations in 268 games. These four defensive-source games have no CB
observations, although their available defensive rows match weekly roster records:

| Game | Available defensive rows | Weekly depth-chart positions in those rows |
|---|---:|---|
| `2025_01_KC_LAC` | 4 | DE, ILB |
| `2025_13_CHI_PHI` | 2 | DT, OLB |
| `2025_13_GB_DET` | 2 | OLB, DE |
| `2025_13_KC_DAL` | 2 | DE |

This is a source-coverage gap, not evidence of zero cornerback targets or participation. Other games
can also have incomplete player coverage; checking that a game appears does not establish a full census.
Do not add missing player-games as zeros. Resolve coverage before treating the sample as representative.

## Notebook and descriptive analysis

`notebooks/01_data_exploration.ipynb` is the current entry point. It loads processed data, checks identifiers
and aggregate reconciliation, audits coverage and missingness, then calculates opportunity-adjusted
rates, tied ranks, Wilson intervals and eligibility sensitivity. It performs no downloads or dataset writes.
The original notebook is retained at `notebooks/archive/01_data_exploration_legacy.ipynb` for history;
its intermediate samples and outputs are not the current analysis.

Rates remain separate by season. When multiple seasons are loaded, the notebook defaults to their
overlapping observed week range. This aligns the nominal window, not necessarily completeness,
opponents, roles or playing time. The eligibility cutoffs (30 targets and 8 observed games) are exploratory.
Defensive snaps include run plays and are not coverage snaps. Wilson intervals are conditional,
pointwise binomial summaries and do not account for target clustering or player selection.

## Adding or refreshing 2026

The official nflverse releases list 2026 weekly advanced defensive statistics, weekly rosters and snap counts.
The importer requires all three compatible inputs, including weekly rosters with PFR IDs and
`depth_chart_position`; availability of one input alone does not establish a usable CB sample.

```bash
uv run python scripts/collect_season.py --season 2026
```

To import files downloaded elsewhere:

```bash
uv run python scripts/collect_season.py --season 2026 --source-dir /path/to/files
```

The directory must contain these files (original nflverse filenames are also accepted):

- `defense_2026.parquet` (`advstats_week_def_2026.parquet`)
- `weekly_rosters_2026.parquet` (`roster_weekly_2026.parquet`)
- `snap_counts_2026.parquet`

Every attempt gets a timestamped directory under `data/raw/2026/`. Validated collections retain the
source bytes, URL, collection/import timestamp, hashes, dimensions, coverage summary and processed
outputs there. Local imports record the import timestamp; original retrieval time is not inferred.
Successful builds update `data/processed/cb_game_2026.parquet`, `cb_season_2026.parquet` and
`cb_coverage_2026.json`. Failed downloads or validation checks record an error and do not publish
processed data. Frozen 2025 files are not replaced. No new snap-count corrections are inferred.

The initial collection attempt failed because outbound downloads were unavailable. The user subsequently
downloaded the required 2026 inputs, and a later direct refresh also succeeded. Publication remains
blocked by source-quality checks: two missing snap records and one target paired with zero defensive
snaps. The notebook reports that validated 2026 data are unavailable and runs on the 2025 baseline.
See `data_quality_2026.md` for the outstanding cases. The latest observed week and source coverage,
rather than the calendar date, determine the usable cutoff.

Official sources:

- <https://github.com/nflverse/nflverse-data/releases/tag/pfr_advstats>
- <https://github.com/nflverse/nflverse-data/releases/tag/weekly_rosters>
- <https://github.com/nflverse/nflverse-data/releases/tag/snap_counts>
- <https://nflreadr.nflverse.com/articles/nflverse_data_schedule.html>

## Regression checks

```bash
uv run python -m unittest discover -s tests -v
uv run python scripts/build_data.py
```

The tests check exact reproduction of the frozen baseline, later-season construction, separation of
player-seasons, rate denominators and missingness, invalid joins/snaps, and local archive import/failure
behavior. Later-season test inputs are explicitly synthetic relabelings of baseline observations,
kept in temporary directories. They are not 2026 observations and are never published as project data.

## Public context for the tracking pilot

The project now permits an older sample and uses free sources. `scripts/collect_context_data.py`
archives NGS receiver summaries, FTN charting for 2022/2025/2026 and 2022 PBP. It stages the
2022 regular-season weeks 1–9 PBP–FTN join, a player-ID bridge and labeled receiver summaries.
These are context tables, not validated CB matchup or separation observations. The current snapshot
is identified by `data/staging/context/latest.json`; each run has a source manifest and join audit.
Missing charting flags are retained as missing. See `data_acquisition.md` for counts, source capability,
access requirements and the matchup measurement contract.

## December 6, 2026: additional 2025 measurement checks

The source-field audit for the new early/late outcome-proxy comparison found two
player-games where `def_completions_allowed + def_ints > def_targets`, and eight
where reported yardage is positive despite zero reported completions. This
prevents assuming that all three counts partition exactly the same target set;
it does not establish which source field is wrong. The prior preparation was
validated for reproduction, joins and documented exposure checks, not certified
as free of upstream attribution discrepancies.

The warnings are retained in `data/processed/cb_source_count_review_2025.csv`.
No authoritative player-game or season count was changed or dropped. Missing
yardage remains missing. The new comparison uses source completion percentage
in one period and recorded INTs per 100 source targets in another, with the latter
labeled as a count ratio rather than a verified target-level probability. No
non-INT denominator is manufactured by subtracting all recorded INTs from targets.
See `docs/coverage_outcomes_2025_specification.md` for scope and limitations.
