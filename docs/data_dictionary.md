# Cornerback data dictionary

## Start here

`data/processed/cb_season_2025.parquet` contains 203 rows. One row is one player in the
observed 2025 regular-season CB sample. The key is `(season, pfr_player_id)`.
Players traded between teams still have one season row, with teams combined in `teams`.

`data/processed/cb_game_2025.parquet` contains 1,812 rows. One row is one recorded
player-game matched to a weekly roster depth-chart position of CB. The key is
`(season, pfr_player_id, game_id)`.

These are observed records, not a complete census of every CB appearance. The season
table's `games` column counts represented games, not necessarily every game the player played.
Four 2025 games contain no CB source records. See `data_provenance.md` for the audit.

## Season table fields

| Field | Meaning | Unit or interpretation |
|---|---|---|
| `season` | NFL season identifier | 2025; separate from calendar year of an individual game |
| `pfr_player_id` | Stable Pro Football Reference player identifier | Use for joins; names can change or repeat |
| `player_name` | Display name from the first represented game | Label, not a join key |
| `teams` | Teams represented in the player's included records | Comma-separated team codes |
| `games` | Distinct included player-games | Observed game count |
| `defensive_snaps` | Sum of cleaned defensive snap counts over included records | Defensive plays, including run plays; not coverage snaps |
| `corrected_snap_games` | Number of included records with a documented snap correction | Audit count |
| `targets` | Sum of source-attributed pass targets | Recorded targets |
| `interceptions` | Sum of recorded interceptions | Interceptions |
| `completions_allowed` | Sum of recorded completions allowed | Completions |
| `times_blitzed` | Sum of recorded blitzes | Source counting statistic |
| `times_hurried` | Sum of recorded QB hurries | Source counting statistic |
| `times_hitqb` | Sum of recorded QB hits | Source counting statistic |
| `sacks` | Sum of recorded sacks | Source counting statistic; can be fractional |
| `pressures` | Sum of recorded pressures | Source counting statistic |
| `tackles_combined` | Sum of combined tackles | Source counting statistic |
| `missed_tackles` | Sum of recorded missed tackles | Source counting statistic |
| `yards_allowed_observed` | Sum of available yards-allowed values | Yards; incomplete when `missing_yards_games > 0` |
| `missing_yards_games` | Included records with missing yards allowed | Missing-record count |
| `targets_missing_yards` | Targets in records whose yards allowed are missing | Targets with incomplete yardage information |
| `receiving_td_allowed_observed` | Sum of available receiving touchdowns allowed | Observed total, potentially incomplete |
| `def_receiving_td_allowed_missing_games` | Records with missing receiving TDs allowed | Missing-record count |
| `air_yards_completed_observed` | Sum of available completed air yards | Observed yards, potentially incomplete |
| `def_air_yards_completed_missing_games` | Records with missing completed air yards | Missing-record count |
| `yards_after_catch_observed` | Sum of available yards after catch | Observed yards, potentially incomplete |
| `def_yards_after_catch_missing_games` | Records with missing yards after catch | Missing-record count |

The complete counting fields are complete within the selected records. That does not prove
that all eligible player-games are present upstream. Missing observations are not filled with zero.

## First analysis quantities

| Quantity | Formula | What you can describe |
|---|---|---|
| Interception total | `interceptions` | Recorded volume in included games |
| Interceptions per 100 targets | `100 * interceptions / targets` | Observed conversion conditional on being targeted |
| Targets per 100 defensive snaps | `100 * targets / defensive_snaps` | Targeting exposure per defensive play; affected by role and run/pass mix |
| Completion percentage allowed | `100 * completions_allowed / targets` | Observed completion frequency among targets |

Keep the denominator positive. For a rate that cannot be calculated, use missing (`NaN`), not zero.
Do not calculate full-window yards per target from incomplete observed yardage totals.
An observed interception rate alone is not a complete measure of coverage ability.

## Current work files

- `notebooks/01_data_exploration.ipynb`: worked reference, validation and descriptive examples.
- `notebooks/02_analysis_workbench.ipynb`: your analysis workspace, starting with the validated 2025 table.
- `scripts/`: collection, joins, corrections, validation and reproducible preparation.

2026 source files have been downloaded, but the season has not passed exposure validation.
No 2026 processed table is currently approved for analysis. See `data_quality_2026.md`.
