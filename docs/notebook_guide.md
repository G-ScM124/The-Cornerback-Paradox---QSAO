# Notebook guide and session checkpoint

**Current handoff:** [Notebook 15](../notebooks/15_complete_numerical_study.ipynb)
opens with seven charts and the full numerical ledger. The feasible quantitative
scope is complete. [Reproduction modes](reproducibility.md) distinguish public
artifact checks from the source-data workflow. Notebook 14 contains the completed
frozen assignment test; film review and Notebook 13 are outside the study.
The session notes below retain earlier checkpoints and do not supersede this status.

| Current notebook | Role |
|---|---|
| 15 | Complete visual/numerical handoff; works from included aggregate outputs |
| 14 | Frozen quantitative assignment assessment against recorded 2022 labels |
| 12 | Expanded 2022 receiver/matchup context and separate 2023 receiver target choice |
| 11 | Assignment completeness and missing-target sensitivity bounds |
| 10 | Positioning/contextual models, matched predictive checks and uncertainty |

The evidence now spans **2022 weeks 1–9 tracking**, **2023 full-season throw
context**, and separate **2024 and 2025 coverage-outcome comparisons**. A directly
comparable 2023 assigned-CB tracking replication remains unresolved. Competition
edition names are not NFL season labels.

## Where to work

Open [09_coverage_measure_validation.ipynb](../notebooks/09_coverage_measure_validation.ipynb)
for the current analytical checkpoint. Gavin has run the two fixed 68-CB
comparisons; add a new cell to load `cb_coverage_validation_uncertainty_2022.csv`
from `PROCESSED`. The [results note](coverage_validation_2022_results.md)
records supportive evidence through later PD credit and inconclusive evidence
through later completion percentage. The [measurement review](coverage_measurement_review.md) and
[fixed specification](coverage_validation_2022_specification.md) explain why,
the expected signs and the phase's stopping point. This numerical validation is
complete; next assemble the final exploratory research synthesis, keeping the
provisional coverage interpretation and broader unresolved questions explicit.

The planned 2024 replication in
[08_coverage_replication_2024.ipynb](../notebooks/08_coverage_replication_2024.ipynb)
is complete. Gavin has run the fixed 60-CB comparisons, all target thresholds,
the early-depth sensitivity, inspected uncertainty and independently reproduced
the single-CB omission range (−0.213725 to −0.103913). The
[2024 results checkpoint](coverage_replication_2024_results.md) records the exact
results and intervals, now consolidated in the shared evidence summary.
The next research objective is coverage measurement and validation, with no
additional outcome-proxy controls selected from the current signs. The open notebook is preserved.
The [2024 preparation note](coverage_replication_2024_preparation.md) explains why
three unresolved source rows do not affect any prespecified cohort. Keep the
2024 results separate from 2025 and retain the original thresholds regardless
of their signs. Existing analytical notebooks have been preserved.

Start with the [consolidated research evidence](research_evidence_summary.md).
It separates the CB comparisons, measurement checks and 2023 context, with exact
cohorts, intervals and claim limits. The original broad question remains open;
this is a research checkpoint, not a final article or ranking.

The analyst's current 2025 work is saved in
[02_analysis_workbench.ipynb](../notebooks/02_analysis_workbench.ipynb), using the
fixed 63-CB cohort. Its point estimates, uncertainty, influence diagnostic and
single early-depth sensitivity are complete. The [results note](coverage_outcomes_2025_results.md)
and [numeric evidence ledger](../data/processed/research_evidence_summary.csv)
provide the source map. Keep the raw and partial associations together; both bands
include zero. No further controls or nonlinearities are selected from these results.
Existing notebook cells and source data were not overwritten by consolidation.

The supporting 2023 throw-opportunity work is in
[07_interception_opportunities_2023.ipynb](../notebooks/07_interception_opportunities_2023.ipynb).
It covers the full defined 2023 PBP pass universe without requiring responsibility
inference. Its play-level outcomes include all defensive positions, not just CBs.
The [supplement specification](interception_opportunity_specification.md) records
the denominators and charting limits. Assignment work remains in
[06_assignment_movement.ipynb](../notebooks/06_assignment_movement.ipynb),
following [05_assignment_validation.ipynb](../notebooks/05_assignment_validation.ipynb),
with the broader coverage measurement in
[04_coverage_measurement_extension.ipynb](../notebooks/04_coverage_measurement_extension.ipynb).
The [assignment results](assignment_validation_results.md) explain the baseline
rules' large-separation bias and the reserved final assignment test.
The [source audit and next-phase plan](bdb2026_compatibility_audit.md) document the
larger 2023 sample, its attribution limits, and the newly prepared broader 2022
assignment measurements. Notebook 03 and the interpretation note remain the
targeted-pass pilot record; its exports do not constitute a completed thesis test.

The [project README](../README.md) provides the reproduction path and links to the
research handoff, including the exported comparison CSV and PNG/SVG figure.
After notebook 03 saves its checkpoints, `uv run --locked python
scripts/export_research_outputs.py` rebuilds those final exports without fitting
another model. Save any cells added interactively before closing the notebook.

| Notebook | Purpose | When to run |
|---|---|---|
| [09_coverage_measure_validation.ipynb](../notebooks/09_coverage_measure_validation.ipynb) | Completed bounded validation of the existing broader early positioning proxy | Current checkpoint: inspect the saved uncertainty in a new cell; see the results note |
| [08_coverage_replication_2024.ipynb](../notebooks/08_coverage_replication_2024.ipynb) | Completed same-method 2024 replication; fixed 60-CB main cohort | Reproduce comparisons, uncertainty loading and influence diagnostic; see the results note |
| [07_interception_opportunities_2023.ipynb](../notebooks/07_interception_opportunities_2023.ipynb) | Current supporting analysis: charted interception-worthy throws versus actual INTs, all defensive positions | Run from the top; interpret the two-by-two counts, then calculate the two conditional proportions in Section 3 |
| [06_assignment_movement.ipynb](../notebooks/06_assignment_movement.ipynb) | Current movement-labeling comparison against the same-sample nearest baselines | Run from the top; assess remaining wide-separation errors before choosing extension scope |
| [05_assignment_validation.ipynb](../notebooks/05_assignment_validation.ipynb) | Current assignment validation: agreement, retention, target recovery and distance bias | Inspect the development/validation diagnostics; final-test agreement is not evaluated |
| [04_coverage_measurement_extension.ipynb](../notebooks/04_coverage_measurement_extension.ipynb) | Source/measurement extension: 2023 compatibility and broader 2022 assignments | Continue coverage-measurement work here; the initial audit cells do not fit a model |
| [03_tracking_exploration.ipynb](../notebooks/03_tracking_exploration.ipynb) | Targeted-pass pilot: sample audit, coverage reference, attribution, correlations, uncertainty, passer comparison and repeatability | Reproduce the pilot from the top; active extension work is in notebook 04 |
| [01_data_exploration.ipynb](../notebooks/01_data_exploration.ipynb) | Worked reference for validated 2025 defensive counts and snaps | When reviewing the separate count/exposure analysis |
| [02_analysis_workbench.ipynb](../notebooks/02_analysis_workbench.ipynb) | Current 2025 analysis: append early/late coverage-outcome comparisons; original pandas exercises retained | Run the first setup cell, then add the new period analysis at the bottom |
| [2022_tracking_preparation.ipynb](../notebooks/preparation/2022_tracking_preparation.ipynb) | Trace raw metadata, assignments, synchronized release coordinates and supporting context into checkpoints | If rebuilding inputs; default uses existing release measurements |

The main notebook does not require the others to run in its kernel. It loads saved
inputs and imports the existing numerical helpers from `scripts/`. The preparation
notebook must also run in the project environment, with its installed dependencies.

An untouched copy of each notebook from before this cleanup is in
`notebooks/archive/*_2026-12-05_before_cleanup.ipynb`. The original tracking notebook
retains every historical output and single-play demonstration. The archive is a
record of exploration, not the recommended execution path.

## What changed in the cleanup

- Replaced the 84-cell tracking scratch sequence with 31 ordered analysis cells,
  including explanations, explicit denominators and a final checkpoint.
- Kept a separate 17-cell preparation notebook with one full tracking scan path;
  raw scans are opt-in through `REBUILD_TRACKING = True`.
- Removed repeated assignment joins, repeated measurement audits and week-one
  prototypes from the main flow. Their original code and outputs remain archived.
- Moved superseded scheme/receiver models and both older bootstrap runs out of the
  main flow. The current analysis retains raw mean/median sensitivity checks and
  uses the route/depth-aware benchmark for its final comparisons.
- Load the saved final bootstrap by default. It is rerun only when
  `RERUN_BOOTSTRAP = True`. The main notebook checks saved settings, point estimates
  and outcome counts against current calculations. After changing source records
  or model code, rerun it even if counts happen to remain unchanged.
- Added the latest period-consistency calculation, which was not yet saved in the
  original notebook, and saved its results alongside the passer comparisons.
- Clarified the different roles of notebooks 01 and 02, preserved the practice
  cells, and removed an unused NumPy import from notebook 02.

The original release, context, attribution and bootstrap input checkpoints were
preserved during cleanup. A compact full-cohort passer-reference pool was rebuilt
from the existing metadata; no new external data were downloaded.

## Current specification

- Source window: 136 games, 2022 weeks 1–9.
- Measured sample: 4,030 of 4,050 primary CB-target candidate assignments, 177 CBs.
- Fixed comparison cohort: 94 CBs with at least 20 measured primary assignments.
- Coverage reference: leave the evaluated CB out of both an additive
  route/scheme/depth regression and a pooled receiver-by-scheme residual correction;
  correction denominator is other-CB record count plus 10.
- Coverage score: average observed-minus-reference release separation on measured
  non-interception primary targets. Lower means less separation than the reference.
- PD outcome: that CB's recorded `passDefensed` flags on non-INT primary targets.
  This does not label every incompletion as CB-created.
- INT outcomes: actual CB interception credit on either primary-only or recorded
  primary-or-secondary assignments, including eligible assignments without geometry.
- Shared assignment records remain flagged; unknown assignments remain unknown.
  Fifteen of the cohort's 64 credited interceptions are outside confirmed primary
  or secondary target assignments and are not added to those rate numerators.

## Results to carry forward

| Comparison | Records / events | Pearson | Spearman |
|---|---|---:|---:|
| Coverage score versus non-INT primary PD rate | 3,273 / 299 | −0.198215 | −0.186283 |
| Same score versus primary INT rate | 3,386 / 45 | 0.043326 | 0.056203 |
| Same score versus primary-or-secondary INT rate | 3,652 / 49 | −0.003738 | −0.011775 |
| Early versus late coverage score; at least ten C/I measurements in each period | 68 CBs | 0.107802 | 0.126503 |

The paired game-weight Bayesian bootstrap has 1,000 valid draws. Both INT
correlation bands include zero. The PD-minus-broader-INT band also includes zero;
do not claim that PD is definitively more strongly related across definitions.
Some other endpoints lie very near zero. Negative linear reference predictions
occurred in 427 draws, with at most six records per draw; they were not clipped.

On the same 3,652 targets, the pooled leave-CB-and-game-out reference has lower
observed log loss and Brier score than passer pooling strengths 25, 50 and 100.
Keep pooled as the main reference and passer versions as sensitivity checks. This
specific model comparison does not establish that passers or QB mistakes do not
matter. Reference probabilities can use later observed games, so this is a
retrospective comparison rather than a prospective forecasting test. Excess INTs
relative to the reference do not identify causal CB credit or luck. The earlier
coverage/INT bootstrap does not supply intervals for these excess-rate correlations.

The split-period check has weak observed consistency at the main threshold and
similar results at thresholds five and fifteen. The stronger result among fourteen
CBs with twenty measurements in each period is a small selected-subgroup result,
not a reason to change the main threshold. This is not a precise latent-reliability
estimate and should not be used for a mechanical attenuation correction.

## Interpretation and next session

**Supported description:** interception rate had little observed association with
our adjusted release-separation measure in this sample.

**Not established:** interception rate fails to identify true coverage quality, or
quarterback mistakes and luck explain most interceptions. The coverage measure's
weak period consistency, rare INT outcomes, target selection and imperfect
assignment scope limit those conclusions. Untargeted routes, avoidance, film
validation and a second tracking-season analysis have not been completed.

The [research interpretation](results_interpretation_2022.md), prepared December 6,
records the measurement, results and inference limits for analysis and editorial
handoff. Interpretation drafting can be delegated; Gavin's analysis work remains
understanding and reproducing the transformations, inspecting the outputs and
evaluating assumptions. Writing and marketing handle article presentation.

Start notebook 03 from the top when reproducing the targeted pilot. Focus on the sample, numerators,
denominators, observed associations and limitations. Do not keep adding models
simply to obtain a stronger relationship. Any stronger claim about the best CBs
needs better-supported coverage measurement or additional validation.

For the assignment extension, notebook 06 remains the latest model diagnostic.
The [movement results](assignment_movement_results.md) record observed improvement
and the remaining distance-tail failure. Weeks 7–9 assignment performance is still
reserved; no 2023 INT comparison has been produced. Notebook 06 reads prepared
outputs and does not refit the model or scan raw tracking on Run All.

Assignment inference is currently paused with unresolved source/movement
disagreements, documented in the [case-review packet](assignment_case_review_2022.md).
Notebook 07 advances a separate supporting question using 18,248 eligible 2023
attempts, rather than declaring the assignment issue solved or replacing
responsibility with proximity. No source labels have been changed and the final
assignment test has not been evaluated. The conditional-proportion exercise is
left for the next analytical step; the preparation script does not fit a model.

The [2023 opportunity checkpoint](interception_opportunity_results_2023.md) now
records the two-by-two counts, passer summaries and conditional game-weight
uncertainty bands. Load `data/processed/passer_opportunity_uncertainty_2023.csv`
in a new cell of notebook 07 to inspect the 48 passers with at least 100 original
attempts. The saved pooled reference includes all passers. The existing notebook
file has not been overwritten to insert these cells, preserving unsaved work in
the open kernel. These are descriptive bands, not an expected-INT model for CBs.

The next notebook-07 check is now prepared in
`data/processed/passer_temporal_validation_2023.csv`: rates from weeks 1–9 predict
actual INTs in weeks 10–18, with no later charting used as a predictor. All later
passers are retained. Both fixed passer references have higher observed losses
than pooled; the worthy-reference change band includes zero. The
[temporal specification](passer_temporal_validation_specification.md) and
[results checkpoint](interception_opportunity_results_2023.md) explain this
retrospective check and its limits. Load the comparison in a new cell of notebook
07; existing open notebook cells are not overwritten. This result does not remove
the unresolved coverage-assignment gate or establish causal QB fault.

Next return to notebook 04 for the
[2022 CB opportunity bridge](cb_opportunity_bridge_2022.md). The newly prepared
`cb_assigned_opportunity_records_2022.parquet` joins the archived FTN flags to the
same 3,652 primary-or-secondary target records for 94 CBs, preserving all 49 actual
CB INT credits. All charting and identity checks are complete. Start with a
two-by-two flag/actual-CB-credit table. The sample remains 2022 weeks 1–9; this is
exploratory context on the original coverage sample, not the unresolved 2023
assigned-CB replication. Notebook 04's setup cell defines `PROCESSED` for loading it.

The original [research plan](research_plan.md) records proposed analyses and source
discovery before this session; this checkpoint records what has actually been done.
No article draft or final CB ranking has been produced by this cleanup.

## Verification

All code cells in the three main notebooks and the optional preparation notebook
were executed in separate fresh Python/IPython processes using the project
environment. Notebook structure, relative links, saved plots, comparison counts
and the final numerical results were checked. A Jupyter kernel could not launch
inside the execution sandbox, so full Jupyter client execution was not verified.
The expensive raw tracking rebuild and 1,000-draw bootstrap were deliberately not
rerun; the default checkpoint paths were verified instead.
