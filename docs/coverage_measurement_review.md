# Coverage measurement: candidate roles and the next bounded check

The 2024 and 2025 planned comparisons are complete. Weak or uncertain INT
associations do not by themselves validate a coverage measure or prove that INT
rate fails to reflect skill. This review assigns explicit roles to the measures
already analyzed; it does not invent a combined score or final player ranking.

| Existing measure | What it measures | Evidence and limitation | Research role |
|---|---|---|---|
| 2022 broader adjusted separation | Relative release positioning against recorded primary receivers, including untargeted assignments; route, scheme, own receiver depth and receiver context | Early/late Pearson 0.4633, conditional band [0.1995, 0.4885]; source responsibility, timing, role and the nine-week window still limit interpretation | Provisional positioning candidate for the next validation |
| 2022 targeted-only separation | Positioning on measured targeted assignments | Less consistent under the shared broader reference; targeting conditions the sample | Retained pilot and selection diagnostic |
| 2024 completion percentage | Observed completion outcomes against source-attributed targets | Early/late Pearson 0.0711, band [−0.1710, 0.2446]; QB, receiver, depth and scheme affect outcomes | Supporting season comparison; limited stable-coverage evidence |
| 2025 completion percentage | Same coarse outcome definition in a distinct season | Early/late Pearson 0.4008, band [0.0799, 0.4337]; improved observed consistency does not remove attribution/context limits | Supporting season comparison; retain the weaker 2024 result alongside it |
| Recorded non-INT PD credit | A credited pass disruption on an eligible primary-target C/I record | Sparse; does not identify all CB-created incompletions or all good coverage | Validation outcome, kept separate from the positioning score |

The broader 2022 candidate is selected for further validation because it directly
measures attributed positioning, includes untargeted observations and already
showed consistency. Its observed INT association is near zero. It is not selected
to maximize that association, and it is not a complete measure of the best CBs.
No arbitrary weighting combines these proxies into one skill index.

## Completed validation exercise

In [notebook 09](../notebooks/09_coverage_measure_validation.ipynb), Gavin tested whether
weeks 1–4 broader adjusted separation lines up with two later weeks 5–9 outcomes:
recorded PD rate and completion percentage on non-interception primary targets.
The existing 68-CB period cohort remains fixed. Expected signs are negative for
PD rate and positive for completion percentage. The
[specification](coverage_validation_2022_specification.md) was written before
these new correlations were inspected. The [completed results](coverage_validation_2022_results.md)
now include the fixed uncertainty check: later PD provides some supportive
evidence for the score's positioning interpretation; later completion percentage
remains inconclusive. Neither validates a complete CB grade.

Preparation fits only the early reference, excludes the evaluated CB from its
reference, and leaves the new correlations for Gavin. There are 8,690 early
reference assignments for 150 CBs across 64 games; 5,696 belong to the fixed
68-CB cohort. Later outcomes contain 1,306 eligible primary-target C/I records in
72 games: 126 PD credits and 786 completions. Twelve CBs have zero later PD
credits. Outcome rows without geometry remain eligible. No unsupported early
reference contexts or negative reference predictions occur in the point fit.

The outcomes provide a different perspective in later games, but neither is
independent gold-standard coverage truth. Both share the same selected target
denominator; scheme, opponents and role persist across games. A CB may prevent
a throw altogether. Do not describe two related outcomes as independent studies
or an association with PD as proof of total coverage ability.

## A stopping point for this phase

Both point comparisons and the fixed game-weight uncertainty procedure are now
documented. The numerical exercise is complete; the next analyst step is to load
its intervals in notebook 09 and interpret both outcomes together. Keep all prior
results. No controls or eligibility rules are changed to get a desired sign.

This gives the exploratory project a bounded validation stage. A completed
research account can report evidence and unresolved limits; it need not claim
to have identified every cause of interceptions. Independent film responsibility
and a second attributed tracking season would strengthen broader claims, but
are not silently assumed or manufactured by proximity labels.

Prepared inputs: `data/processed/cb_coverage_validation_2022.parquet`, with source,
code, specification and output hashes in the matching metadata JSON. Full early
reference rows and later outcome rows are retained under
`data/staging/coverage_validation_2022/`. Reproduce with
`uv run --locked python scripts/prepare_coverage_validation_2022.py`.
Existing notebooks, research results and source tables are preserved. No new
validation correlations or uncertainty estimates were computed during source
preparation; they were subsequently run and documented in the results checkpoint.
