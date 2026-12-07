# Data acquisition and matchup preparation

**December 6 status update:** the targeted 2022 pilot has now been measured and
analyzed; the broader research remains in progress. The
[compatibility audit](bdb2026_compatibility_audit.md) records the complete local
2023 tracking inventory, assignment/timing limits, and the new broader 2022 route
measurements. Earlier source-discovery and pilot instructions below describe the
acquisition stage and are not the current analysis-completion status.

## Decision

Use free sources. A current-season sample is desirable for the article, but an older
sample is acceptable when it provides better matchup measurement. Keep a current-season
context sidebar distinct from the sample used to test the thesis.

The **NFL Big Data Bowl 2025 release** remains the better documented matchup candidate,
but its official competition download has been removed at the host's request. Public
Kaggle archives still list all 13 original filenames. A direct read of the Alexander
Meau archive's `games.csv` confirms **136 games from 2022, weeks 1–9**; a read of
`player_play.csv` confirms the primary/secondary coverage matchup columns. Full tracking
and assignment quality are not yet validated. Removal from the original page does not
establish that every copy of the data has disappeared.

The **2026 Analytics release** is an available official alternative: its live explorer
shows 37 CSV files totaling 863.84 MB, including 18 input/output tracking pairs and
`supplementary_data.csv`. The training filenames identify the **2023 NFL season**;
the supplementary preview also contains 2024 records, which must not be assumed to
have matching public tracking. Competition years are not NFL season labels.

## What is collected and validated

The latest public context snapshot is recorded in `data/staging/context/latest.json`.
Its pointer identifies the immutable source manifest and the staged output directory.
The sources are retained with dimensions, schemas, SHA-256 hashes, collection/import
method and HTTP metadata where available.

| Material | Observed preparation result | Permitted interpretation |
|---|---|---|
| 2022 regular-season PBP in weeks 1–9 | 23,673 rows from 136 games | A play-context universe, not 23,673 targets |
| PBP joined to FTN charting | 19,978 matched; 3,695 unmatched rows retained | Charting completeness is explicit; missing flags are not false |
| Rows containing a receiver ID | 8,859; 8,829 have FTN matches and 30 do not | Candidate target-linked records; no CB assignment has been inferred |
| NGS receiving summaries for 2022, 2025 and 2026 | 3,671 regular-season rows | Receiver context only; weekly and season summaries are labeled separately |
| Player ID bridge | 11,941 unique NFL-ID mappings to GSIS and PFR IDs | Identity joins only; do not use current positions to classify historical CBs |
| FTN raw charting | Archived for 2022, 2025 and 2026 | Includes contextual flags; availability does not imply matchup attribution |

The staged outputs are `play_context_2022.parquet`, `play_context_2022_audit.json`,
`receiver_summaries.parquet`, and `player_id_crosswalk.parquet`. No rankings,
models, CB-created incompletion labels or receiver–CB distances were produced.

Public receiver summaries include week-zero season aggregates and positive-week
summaries. These must not be counted together or used as interchangeable baselines.
The 2022 PBP pilot window is fixed explicitly to weeks 1–9; other public source files
remain archived in full. Preserve the resulting FTN attribution and ShareAlike terms.

## Source capability comparison

| Source | Matchup assignment | Separation | Decision |
|---|---|---|---|
| Existing PFR defensive game statistics | Attributed defensive counts, not a receiver–CB table | No tracking separation | Keep for the existing 2025 baseline and current context |
| Public NGS receiving summaries | No assigned CB field | Receiver-week average nearest-defender separation | Collected as context; cannot manufacture a CB matchup |
| Public FTN charting | Game/play context, not a responsible-CB mapping | No separation field documented | Collected for drops, throwaways, catchability and other context |
| Big Data Bowl 2025 release | Primary and secondary coverage matchup columns verified in a public archive | Coordinates documented; event and pair coverage still need a pilot audit | Official download removed; public archive lists all 13 files |
| Big Data Bowl 2026 Analytics | Targeted receiver and defensive coverage roles; no explicit responsible receiver–CB pair documented | Coordinates before and after release for included players | Verified live file listing and outcome preview; alternative pilot with attribution limitations |
| PFF All-Coverage | Provider documents assignments and matchup separation | Route-context charting, not necessarily raw yard distances | Relevant but no free project access established; no purchase planned |

## Big Data Bowl 2025 access and files

Official access: <https://www.kaggle.com/competitions/nfl-big-data-bowl-2025/data>

After sign-in, the user supplied a screenshot of the README stating that the host
removed the dataset. Further sign-in attempts cannot restore that official download.

Two public mirrors were checked through Kaggle's dataset metadata and file-list API:

- <https://www.kaggle.com/datasets/alexandermeau/nfl-big-data-bowl-archived-data-2025>
- <https://www.kaggle.com/datasets/marriottgiftmumba/nfl-big-data-bowl-2025>

Both list `games.csv`, `players.csv`, `plays.csv`, `player_play.csv`, and tracking weeks
1–9 with identical reported file sizes, totaling 8,171,097,577 uncompressed bytes.
Matching sizes do not prove byte identity or authenticity. Direct CSV retrieval from
the first mirror succeeded for `games.csv` and all 354,727 rows of `player_play.csv`
(52,533,762 bytes; SHA-256
`4dfeba939d0b56e9fca6044c1df709879a22ed239389e155afba571915bd5852`).
Of those player-play rows, 43,484 have a primary matchup ID and 2,387 a secondary ID;
these are not CB-only target counts. The sum of `hadInterception` is 193 before any
study exclusions. The first 10,000 rows of week-one tracking were inspected as a
streamed sample; they contain pre/post-snap frames, `pass_forward`, `pass_arrived`
and `pass_outcome_caught`. This does not establish event completeness on incompletions
or interceptions. These source checks were performed in memory; the full tracking
archive was not collected and no new analytical table was promoted. The mirrors
use different uploader-selected license labels (Apache 2.0 and MIT); those labels are
not evidence that the uploaders can replace the original NFL/PFF terms. Retain original
attribution and terms, and record the mirror as the actual retrieval source.

Several GitHub search results were also checked against repository file trees.
The examined analysis repositories lacked the tracking/assignment files; two held only
`games.csv`. A separate regional-event repository has 122 tracking files for 2021,
but its documented scouting table lacks explicit receiver–defender assignments.

For the archive pilot, start with the four base tables and one tracking week:

- `games.csv`
- `players.csv`
- `plays.csv`
- `player_play.csv`
- `tracking_week_1.csv`

Use the first tracking week to validate joins and event coverage before collecting all
nine weeks. The eventual study requires the full approved window; a one-week pilot is
not sufficient evidence for the article's population-level conclusions.

The rules permit non-commercial research and education and restrict redistribution of
raw competition data. Check the intended publication use against the actual terms;
free access does not grant blanket republication or commercial rights. Keep raw files
private and publish only appropriately permitted derived work. This is a source-use
condition to resolve before publication, not a finding about football.

## Big Data Bowl 2026 alternative

Official Analytics data: <https://www.kaggle.com/competitions/nfl-big-data-bowl-2026-analytics/data>

Start with `supplementary_data.csv`, `train/input_2023_w01.csv`, and
`train/output_2023_w01.csv`. The live supplementary preview contains actual rows for
completions, ordinary incompletions and an interception; its dictionary distinguishes
`C`, `I`, and `IN`. It also documents route, pass length, scheme and penalty context.
This is a viable source to inspect, not a completed validation of the thesis sample.

`player_role="Defensive Coverage"` is a role, not a responsible-CB assignment. A
nearest defender at arrival must not silently become the assigned coverage defender.
The output includes only selected players (`player_to_predict`); audit which receivers
and defenders have both release and arrival observations, including missingness by
outcome. Input and output frame IDs restart separately and cannot be joined as one
timeline without verifying the boundary. No all-route avoidance denominator has been
established. Ball landing coordinates describe the realized throw and must not leak
into a purported pre-throw QB decision model.

## What our existing libraries provide

The project uses **nflreadpy 0.1.5**, confirmed from the installed environment. The
source of each loader and existing staged schemas were checked; installing another
wrapper around the same nflverse tables will not create tracking or matchup fields.

| Loader | Useful information | Remaining gap |
|---|---|---|
| `load_pfr_advstats(stat_type="def")` | Defender-level counts and attributed targets for the baseline | No per-target assigned receiver or coordinates |
| `load_pbp()` | Pass outcomes, QB/receiver/interceptor IDs and game situation | No responsible-CB assignment or separation |
| `load_nextgen_stats(stat_type="receiving")` | Receiver-week/season separation summaries already collected | Nearest-defender average, not a WR–CB pair observation |
| `load_ftn_charting()` | Catchability, drops, throwaways and interception-worthy context already collected | No responsible-CB pair or raw tracking |
| `load_participation()` | On-field personnel and available route/coverage context | Presence on the field is not assignment; 2023 onward is released after the postseason |

NumPy and pandas will calculate distances and join these tables after collection;
Matplotlib will display results. They do not supply the missing underlying observations.

## Measurement contract for the pilot

The preparation output will retain the source game, play, defender and receiver IDs.
One row represents a documented primary coverage matchup on a play. Secondary and
shared responsibility must remain labeled; they must not quietly become exclusive
coverage or duplicate interception credit.

| Prepared item | Source or preparation rule |
|---|---|
| Game and play keys | `gameId` and `playId`; bridge to PBP through `old_game_id` and `play_id` |
| Historical CB position | `players.csv` position from the released sample |
| Assigned receiver | `pff_primaryDefensiveCoverageMatchupNflId`; preserve missing assignments |
| Additional responsibility | `pff_secondaryDefensiveCoverageMatchupNflId` and coverage assignment |
| Whether assignment was targeted | Receiver-level `wasTargettedReceiver`; validate against play outcome |
| Outcome | Keep `C`, `I` and `IN` distinct: completion, ordinary incompletion, interception |
| Interception credit | Player-level `hadInterception`; distinguish the covering CB from the actual interceptor |
| Direct disruption proxy | Preserve `passDefensed` as a source flag; verify its definition and overlap with interceptions |
| Separation at release | Distance between the assigned pair at the same verified release frame |
| Separation at arrival | Distance at a verified arrival frame if available, with event and frame IDs retained |
| Missing or ambiguous tracking | Explicit quality reason; no substituted nearest defender or invented zero distance |
| Route and coverage context | Receiver route, defender assignment, coverage scheme and available throw context |

Distances use both players' coordinates in yards at the **same frame**. An outcome
event after a dropped or incomplete ball is not silently substituted for arrival.
Retain event availability by outcome so completed passes cannot become the only
measurable sample without detection. Release and arrival measurements stay separate.

The preparation audit must reconcile duplicate keys, unmatched IDs, assignments to
the wrong team, primary/secondary overlap, target-label consistency, event timing,
missing coordinates and interceptor attribution. Retain unmatched records and reasons
for review. Actual exclusion and comparison choices belong to the subsequent analysis.

## Remaining preparation gates

1. Acquire a small pilot from the verified 2025 archive or the official 2026 alternative,
   preserving the exact source and applicable original terms.
2. Validate real schemas, sample scope, pair attribution and event coverage. Do not
   combine the 2022 and 2023 tracking candidates as if they were the same sample.
3. Build and audit one tracking-week pilot using the measurement contract.
4. Extend to the full available window and summarize measurement coverage.
5. Hand over labeled measurements and a data dictionary for analyst decisions.

The refreshed 2026 defensive snapshot still fails exposure validation. It has not been
promoted to processed data, and it does not block the older tracking pilot.

## Sources

- NFL competition description and dictionary: <https://www.kaggle.com/c/nfl-big-data-bowl-2025/data>
- Competition rules: <https://www.kaggle.com/c/nfl-big-data-bowl-2025/rules>
- 2025 public archive: <https://www.kaggle.com/datasets/alexandermeau/nfl-big-data-bowl-archived-data-2025>
- 2026 official Analytics files: <https://www.kaggle.com/competitions/nfl-big-data-bowl-2026-analytics/data>
- Installed library API: <https://nflreadpy.nflverse.com/api/load_functions/>
- Participation data and release schedule: <https://nflreadr.nflverse.com/reference/load_participation.html>
- Primary research describing the 2022 sample: <https://doi.org/10.1093/jrsssa/qnaf185>
- PFF All-Coverage methodology: <https://www.pff.com/news/nfl-advanced-coverage-grade>
- NGS dictionary: <https://nflreadr.nflverse.com/articles/dictionary_nextgen_stats.html>
- FTN dictionary: <https://nflreadr.nflverse.com/articles/dictionary_ftn_charting.html>
- FTN attribution and license: <https://nflreadr.nflverse.com/reference/load_ftn_charting.html>
- nflverse data license: <https://github.com/nflverse/nflverse-data/blob/main/LICENSE.md>
