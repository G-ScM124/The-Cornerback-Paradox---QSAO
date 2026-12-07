# 2024 replication: preparation checkpoint

The same-method 2024 comparison is prepared. **No 2024 correlations
or uncertainty results were calculated during source preparation.** Gavin has
since run the analytical cells; the subsequent
[2024 results checkpoint](coverage_replication_2024_results.md) now records the
matched uncertainty calculations. Open
[notebook 08](../notebooks/08_coverage_replication_2024.ipynb), run from the top,
and inspect the main three-row comparison and the early-depth sensitivity.

## Fixed design and available sample

The [specification](coverage_replication_2024_specification.md) was recorded before
collecting 2024. It retains the 2025 provider, weekly CB definition, early weeks
1–9 / late weeks 10–18 split, count aggregation, five represented games per
period, main 20-target cutoff and 10/30-target sensitivities. It repeats the
completion-percentage outcome proxy, not the 2022 tracking-separation study.

| Preparation scope | Count |
|---|---:|
| Regular-season games in upstream defense and snap sources | 272 each |
| Games with roster-matched candidate CB records | 267 |
| Candidate CB player-games / CBs | 1,700 / 181 |
| Unresolved target / defensive-snap contradictions | 3 |
| Validated comparison-scope player-games / CBs | 1,081 / 73 |
| Main eligible CBs | 60 |
| Main early / late source targets | 2,346 / 2,140 |
| Main CBs missing early target-weighted aDOT | 0 |

| Minimum targets in each period | Minimum represented games in each period | Candidate eligible CBs | Validated eligible CBs |
|---|---:|---:|---:|
| 10 | 5 | 73 | 73 |
| **20 (main)** | **5** | **60** | **60** |
| 30 | 5 | 33 | 33 |

Exact player-ID sets, not just counts, match at every threshold. Included period
counts and rates also match their original full-source candidate aggregations.
No qualifying player's rows were dropped, corrected or imputed.

## Full-season source gate remains blocked

The unrestricted season build correctly failed because these three source rows
report a target with zero defensive snaps:

| Player | Week / team | Source targets | Defensive snaps | Represented early / late games |
|---|---|---:|---:|---|
| Corey Ballentine | 2 / GB | 1 | 0 | 2 / 2 |
| Tremon Smith | 8 / DEN | 1 | 0 | 1 / absent |
| Michael Davis | 18 / WAS | 1 | 0 | 1 / 4 |

All fail the already fixed five-game rule in at least one period, even using all
their reported records. They therefore belong to none of the planned cohorts.
The specification was amended before inspecting associations to validate the
union of the three eligible groups independently. The preparation stops if any
unresolved exposure affects a player in that union; it never silently removes
such a player. All candidates and issue rows are retained in staging.

Official gamebooks corroborate zero defensive participation for Ballentine and
Davis in their respective games; they do not justify inventing positive defensive
snap counts. The Panthers' account of a failed fake punt in the Denver game does
not establish which receiver Tremon Smith was responsible for or resolve his
source target. These discrepancies remain unresolved.

- [Colts–Packers official gamebook](https://static.www.nfl.com/image/upload/v1726509661/gamecenter/7d405000-1312-11ef-afd1-646009f18b2e.pdf), playtime table, PDF page 16.
- [Commanders–Cowboys official gamebook](https://static.www.nfl.com/image/upload/v1736164905/gamecenter/45c248de-1313-11ef-afd1-646009f18b2e.pdf), playtime table, PDF page 17.
- [Panthers' fake-punt explanation](https://www.panthers.com/news/panthers-fake-punt-attempt-was-about-finding-an-edge).

The archive manifest still records the full build as failed. The new
`cb_game_replication_2024.parquet` is explicitly a **validated comparison-scope
table**, not an unrestricted validated season table.

## Source limitations retained

The source archive is
`data/raw/2024/20261207T010814681445Z/`, with original parquet bytes, URLs, HTTP
metadata and SHA-256 checksums in `manifest.json`. Sources are nflverse's weekly
PFR advanced defense, weekly rosters and snap counts. Joins use player/team/week
for the weekly roster role and game/player/team for snaps.

There are 762 regular-season defensive source records without a matching weekly
roster record across all positions. They cannot be assumed to be CBs. Five source
games have no matched CB candidate rows: `2024_13_LV_KC`, `2024_13_MIA_GB`,
`2024_13_NYG_DAL`, `2024_17_ARI_LA`, and `2024_17_KC_PIT`. Source appearances and
represented games are not a complete participation census.

Within the validated comparison scope, six player-games have completions plus
INTs greater than targets; four have positive yards with zero completions, and
67 have missing yards. These values are retained and flagged. Completion
percentage is summed completions divided by summed targets. Recorded INTs per
100 source targets are described as **density**, not a verified assigned-target
probability. We do not subtract INTs from targets. No yardage model is added.

## Reproduction and preservation

From the project environment:

```bash
uv run --locked python scripts/prepare_coverage_replication_2024.py \
  --archive data/raw/2024/20261207T010814681445Z
```

Prepared tables and audits are named `cb_coverage_*2024*` under `data/processed/`.
The full candidate pool, unresolved rows and cohort membership verification are
under `data/staging/coverage_replication_2024/`. The preparation metadata records
source/code/specification hashes and output hashes, checked on notebook startup.

The reusable period helper now accepts an explicit season while keeping its
2025 default. All five existing 2025 preparation tables were reproduced exactly
in memory; original 2025 data, draws and numerical result files were not rewritten.
Only the helper-dependency provenance was refreshed, followed by the consolidated
evidence provenance. Existing notebooks were not overwritten.

Verification covers 46 unit tests, the actual 2024 preparation command, all saved
source/output hashes and the new notebook's setup/audit cells. Analytical cell
syntax was checked, but those cells were left unexecuted for Gavin at that stage.
He subsequently supplied their results, and the same fixed-cohort 1,000-draw
game-weight uncertainty procedure is now saved and documented in the results note.
Do not add 2024 to the consolidated results ledger until those results and their
limitations have been reviewed.
