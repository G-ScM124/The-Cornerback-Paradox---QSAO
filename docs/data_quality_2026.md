# 2026 validation review

## Status

The collection at `data/raw/2026/20261128T230852353950Z/` downloaded all three
required inputs. The manifest records `status: failed` because the merged CB sample
contains missing defensive snap counts. A further diagnostic also found one positive
target count paired with zero defensive snaps. No processed 2026 tables have been published.

The candidate sample has 1,145 player-game rows and 177 distinct players, covering observed
weeks 1–12 and 163 games. These are candidate-sample dimensions, not a validated final sample.

| Player | PFR ID | Game | Recorded targets | Raw defensive snaps | Review status |
|---|---|---|---:|---|---|
| Riq Woolen | `WoolTa00` | `2026_01_WAS_PHI` | 5 | Missing (snap join unmatched) | Candidate correction: 70; not applied |
| Amani Oruwariye | `OruwAm00` | `2026_09_JAX_BAL` | 0 | Missing (snap join unmatched) | Unresolved; do not infer zero from a missing row |
| Tacario Davis | `DaviTa01` | `2026_09_CIN_ATL` | 1 | 0 | Unresolved contradiction; verify target attribution and snap count |

## Evidence and next preparation actions

For Woolen, NBC Sports Philadelphia's Week 1 snap-count report and Footballguys'
2026 team snap-count table report 70 defensive snaps. The full NBC page and direct PFR
game pages returned access errors during this review. Keep 70 as a candidate until the
evidence can be retained and the correction documented in the reproducible pipeline.

- <https://www.nbcsportsphiladelphia.com/nfl/philadelphia-eagles/eagles-snap-counts-takeaways-from-a-lopsided-week-1-vs-commanders/751208/>
- <https://www.footballguys.com/stats/snap-counts/teams?team=PHI&type=snap-counts&year=2026>

For Oruwariye, weekly roster classification alone does not prove participation. Review the
gamebook, participation/inactive list and identifier mapping before assigning an exposure value
or deciding whether the advanced-stat row belongs in the sample.

For Davis, review the gamebook and snap/target sources. Do not manufacture a snap count from
his one target or two recorded tackles, and do not erase the target merely to pass validation.

PFR game references for the two unresolved cases:

- <https://www.pro-football-reference.com/boxscores/202611050rav.htm>
- <https://www.pro-football-reference.com/boxscores/202611080atl.htm>

Once the discrepancies are verified, preserve the raw values, record the resolution and its
source, rerun validation, and publish the 2026 tables. The analyst workbench can proceed with
2025 while this review continues. No unresolved rows have been silently dropped or imputed.

## Later refresh

The direct collection at `data/raw/2026/20261202T010337404104Z/` succeeded in downloading
all three sources. Its candidate CB sample contains 1,146 rows and 177 players over observed
weeks 1–12. The same Woolen, Oruwariye and Davis exposure discrepancies remain. The new
candidate count reflects the refreshed source and does not replace the historical audit above.
The importer correctly refused publication. Network access is no longer the blocker.

The older tracking pilot described in `data_acquisition.md` can proceed independently of
these unresolved current-season exposure values.
