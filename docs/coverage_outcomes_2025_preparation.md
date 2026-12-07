# 2025 supporting comparison: prepared data checkpoint

December 6, 2026. The [specification](coverage_outcomes_2025_specification.md) fixes
the proxy, periods and eligibility before new correlations are computed. This
step prepares counts and rates, leaving the main association for Gavin's analysis.

## Available sample

| Period | Weeks | Observed games | Player-games | Source targets | Completions allowed | Recorded INTs |
|---|---|---:|---:|---:|---:|---:|
| Early | 1–9 | 134 | 911 | 3,933 | 2,454 | 69 |
| Late | 10–18 | 134 | 901 | 3,787 | 2,299 | 80 |

The input represents 203 players over 268 of 272 source games. These are observed
source records, not a census of every CB appearance. Counts reconcile exactly to
the authoritative input; no source row or value was dropped or corrected.

| Minimum targets in each period | Minimum observed games in each period | Retained CBs | Early targets | Late targets |
|---|---|---:|---:|---:|
| 10 | 5 | 77 | 2,734 | 2,606 |
| **20 (main)** | **5** | **63** | **2,434** | **2,217** |
| 30 | 5 | 36 | 1,529 | 1,453 |

The main cohort remains 63 regardless of its results. The other thresholds
describe support/sensitivity, not thresholds to select a stronger correlation.
Rates use summed counts, not the mean of weekly percentages.

## Measurements and interpretation

The main predictor is **early completion percentage allowed**, a coarse source-
attributed coverage-outcome proxy affected by opponents, role, target selection,
depth and other factors. The main outcome is **late recorded INTs per 100 source
targets**, a count ratio with unverified exact numerator/denominator play alignment.
It is not labeled a literal interception probability on assigned targets.

Compare early with late completion percentage first to assess period consistency,
and early completion percentage with later INT density for the main question.
Different periods avoid a direct same-play completion/INT identity. They do not
create causal identification or establish true CB ability. Average target depth
is retained as context, not presented as an adjustment already made.

Two source player-games have completions plus INTs exceeding targets; eight have
positive yards with zero completions; 171 have missing yardage. Those warnings
are preserved in `cb_source_count_review_2025.csv`. No non-INT completion denominator
is manufactured, and no yardage-based score is fitted. They do not justify silently
changing counts, dropping players or replacing missing yards with zero.

The 2026 exposure discrepancies remain unresolved; no candidate table is promoted
or mixed into this comparison. Original 2022/2023 checkpoints are unchanged.

## Where to work

Use **02_analysis_workbench.ipynb**, the existing 2025 analysis workspace. Run its
first setup cell to define `ROOT`, pandas and Matplotlib, then append the period
analysis. Existing exercises and unsaved cells are not overwritten. Load
`data/processed/cb_coverage_period_pairs_2025.parquet` and select `main_cohort`:
the main analysis has 63 CB rows. The helper has not computed their correlations.

Prepared files, all under `data/processed/`:

- `cb_coverage_periods_2025.parquet`: represented player/period counts and rates.
- `cb_coverage_period_pairs_2025.parquet`: early/late fields and fixed eligibility.
- `cb_coverage_period_support_2025.csv`: support by threshold.
- `cb_coverage_period_audit_2025.csv`: aggregate counts and sample coverage.
- `cb_source_count_review_2025.csv`: preserved source warnings.
- `cb_coverage_periods_2025_metadata.json`: input/helper/specification hashes.

Reproduce with `uv run --locked python scripts/prepare_coverage_periods_2025.py`.
