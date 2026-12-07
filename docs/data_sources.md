# Data sources

| Source | Use in this study | Attribution limit |
|---|---|---|
| NFL/PFF, Big Data Bowl 2025 edition | 2022 weeks 1–9 tracking, players, plays and recorded coverage matchups | Competition edition is not NFL season; recorded labels are not independent coverage truth |
| NFL, Big Data Bowl 2026 Analytics edition | Selected 2023 tracking and receiver target-choice context | A defensive coverage role does not identify the responsible CB |
| nflverse play-by-play, rosters and identifiers | Outcomes, game context, exposure and identity joins | Presence on a play is not coverage responsibility |
| FTN charting via nflverse | Retrospective throw context, including interception-worthy flags | Context is not causal QB blame |
| PFR defensive statistics via nflverse | Separate 2024/2025 completion and interception comparisons | Aggregated outcome proxies do not reproduce tracking separation |
| Next Gen Stats receiving summaries | Receiver context/source evaluation | Nearest-defender summaries are not assigned CB–WR distances |

Source routes retained from the study's acquisition records:

- [Big Data Bowl 2025 description and dictionary](https://www.kaggle.com/competitions/nfl-big-data-bowl-2025/data)
- [Big Data Bowl 2025 rules](https://www.kaggle.com/competitions/nfl-big-data-bowl-2025/rules)
- [2025-edition archive used during source acquisition](https://www.kaggle.com/datasets/alexandermeau/nfl-big-data-bowl-archived-data-2025)
- [Big Data Bowl 2026 Analytics](https://www.kaggle.com/competitions/nfl-big-data-bowl-2026-analytics/data)
- [nflreadpy data loaders](https://nflreadpy.nflverse.com/api/load_functions/)
- [FTN data dictionary](https://nflreadr.nflverse.com/articles/dictionary_ftn_charting.html)
- [FTN attribution and license](https://nflreadr.nflverse.com/reference/load_ftn_charting.html)
- [nflverse data license](https://github.com/nflverse/nflverse-data/blob/main/LICENSE.md)

These are source references, not a guarantee of present download availability.
The original 2025-edition competition download was removed during acquisition;
a mirror's license label does not replace the original NFL/PFF terms.
Raw tracking, provider tables and fitted checkpoints are excluded from this repository.

The [source-integrity records](../data/processed/numerical_study/source_integrity.csv)
retain dependency paths and hashes from the original snapshots. Many listed
inputs are intentionally absent from this aggregate-results repository. Literature
references are retained in the [coverage-avoidance bibliography](../data/references/coverage_avoidance_sources.json).
See [third-party notices](../THIRD_PARTY_NOTICES.md) for attribution boundaries.
