# Returning charted throw context to the original 2022 CB sample

December 6, 2026. The 2023 temporal comparison did not show an improvement from
either of the two fixed passer references over pooled. This next preparation
step joins archived 2022 FTN assessments to the existing assigned-target records;
it does not turn those unsuccessful references into CB-adjustment weights.

## Scope and checks

| Item | Count |
|---|---:|
| Fixed original-cohort CBs | 94 |
| Recorded primary-or-secondary assigned-target records | 3,652 |
| Distinct offensive plays | 3,562 |
| Context joins | 3,652 |
| Known interception-worthy flags | 3,652 |
| Actual CB-credited INTs in those records | 49 |
| Confirmed outcome, target-ID, passer-ID or INT-credit conflicts | 0 |
| Unknown identity/outcome verification flags | 0 |

This returns to **2022 weeks 1–9**. It is not a 2023 CB-coverage replication.
The cohort and target assignments are unchanged. No responsibility is inferred,
no coverage model is refitted, and no new correlation is computed by preparation.
The reserved 2022 assignment-model agreement test remains unscored. Earlier main
coverage research has already used these games; the new context bridge is exploratory.

The source is `data/processed/cb_target_risk_reference_2022.parquet`, restricted
to IDs in `cb_coverage_cohort_2022.parquet`, joined by numeric game/play ID to
the archived 2022 PBP/FTN snapshot under `data/staging/context/latest.json`.
The original 2022 pointer and source files are unchanged. Numeric player IDs map
through the saved GSIS bridge, without name matching. All 49 credited CB picks
agree with the independent PBP interceptor identity.

## Units and interpretation

`charted_interception_worthy` is a retrospective **play-level** assessment from
FTN Data via nflverse. `actual_CB_interception` is that specific record's source
CB credit, checked against PBP. It is not `passResult == IN`: an interception
play can belong to a different defender. There are 103 assigned-target records
on interception plays but only 49 actual cohort-CB credits in these records.

A shared play may contribute more than one CB record and repeat its charted
flag. This does not give each CB an exclusive interception opportunity. The
record count is not a unique-throw count, and observations sharing a game/play
are dependent. Unknown charting would remain missing, not false; a confirmed
source identity conflict would stop the analytical checkpoint for review.

First inspect the two-by-two table of play-level worthy flag versus **specific
CB** interception credit. A later per-CB descriptive aggregation must retain
these denominators and shared-assignment limits. Do not interpret the flag as
causal QB fault, mechanically correct labels, or use its rate as an externally
validated expected-interception probability.

## Analyst results and scope decision

The observed two-by-two counts are 3,382 not-worthy/no-CB-INT, five not-worthy/CB-INT,
221 worthy/no-CB-INT, and 44 worthy/CB-INT. Thus 44/49 (89.8%) of assigned-record CB
credits carry the worthy flag, while 44/265 (16.6%) of flagged CB assignment records
produce a pick credited to that CB. The 221 are not automatically missed picks;
some plays were intercepted by another defender. These pooled descriptions do
not isolate cause or grant each repeated assignment an exclusive opportunity.

Individual support: ten CBs have zero flagged records, 65 have one to four, 19
have five to nine, and none has ten. Keep this as pooled context; do not construct
stable individual conversion rankings or an expected-INT adjustment from these
sparse within-CB counts. No new individual conversion model is fitted. The next
separate analysis is the [2025 outcome-proxy comparison](coverage_outcomes_2025_preparation.md).

## Use and reproduction

The next analytical cell belongs in notebook 04, returning to the broader CB
measurement after the separate notebook-07 2023 supplement. Run notebook 04's
first setup cell to define `PROCESSED`, then load:

```python
cb_opportunities = pd.read_parquet(
    PROCESSED / "cb_assigned_opportunity_records_2022.parquet"
)
cb_counts = pd.crosstab(
    cb_opportunities["charted_interception_worthy"],
    cb_opportunities["actual_CB_interception"],
).reindex(index=[False, True], columns=[False, True], fill_value=0)
display(cb_counts)
```

The helper is `uv run --locked python scripts/prepare_cb_opportunity_context.py`.
Prepared data, availability CSV and source-hash metadata are in `data/processed/`
under `cb_assigned_opportunity_*2022*`. Existing notebooks are not overwritten to
insert the new cell, preserving interactively added or unsaved work.
