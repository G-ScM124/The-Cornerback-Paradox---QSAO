# Third-party sources

The MIT license covers the project's original software and documentation.
It does not relicense NFL, PFF, FTN, PFR, Next Gen Stats, Kaggle or nflverse
datasets, provider annotations, third-party publications, or dependency packages.
Their own notices and terms remain applicable.

The public handoff includes code, aggregate study outputs, charts and source
references. Raw tracking, provider tables, player-level source snapshots and
computational checkpoints are excluded. Obtain input data separately through
the source routes documented in [data acquisition](docs/data_acquisition.md).
The original BDB dataset terms cannot be inferred from a mirror uploader's
chosen license label.

| Source | Role |
|---|---|
| NFL / PFF, Big Data Bowl 2025 edition | 2022 weeks 1–9 tracking and recorded matchup labels |
| NFL, Big Data Bowl 2026 Analytics edition | Selected 2023 tracking; receiver-level target-choice supplement |
| nflverse play-by-play and identifier sources | Outcomes, play context and identifier joins |
| FTN Data via nflverse | Retrospective charted throw context; no causal QB-fault labels |
| PFR defensive statistics, nflverse rosters and snaps | Separate 2024/2025 completion and INT-count-ratio comparisons |

Original source links, collection details and caveats are retained in
[data acquisition](docs/data_acquisition.md), [data provenance](docs/data_provenance.md)
and the study's saved source/hash records. Literature references are in
[coverage_avoidance_sources.json](data/references/coverage_avoidance_sources.json).
Aggregate outputs remain subject to relevant source attribution and terms;
the code license does not establish dataset redistribution rights.
