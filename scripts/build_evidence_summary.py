"""Compile saved research results into an evidence ledger; fit no new models."""

from hashlib import sha256
import json

import pandas as pd

from validate_assignment_rules import PROJECT


def build():
    data = PROJECT / "data/processed"
    sources = {
        "routes": data / "cb_route_comparison_uncertainty_2022.csv",
        "periods": data / "cb_coverage_period_uncertainty_2025.csv",
        "depth": data / "cb_coverage_depth_sensitivity_2025.csv",
        "replication_periods": data / "cb_coverage_period_uncertainty_2024.csv",
        "replication_depth": data / "cb_coverage_depth_sensitivity_2024.csv",
        "replication_influence": data / "cb_coverage_influence_2024.csv",
        "validation": data / "cb_coverage_validation_uncertainty_2022.csv",
        "opportunities": data / "interception_opportunities_2023.parquet",
        "temporal": data / "passer_temporal_validation_2023.csv",
    }
    tables = {key: pd.read_csv(path) for key, path in sources.items() if key != "opportunities"}
    scope_paths = {
        "routes": data / "cb_route_comparison_uncertainty_2022_metadata.json",
        "bridge": data / "cb_assigned_opportunity_records_2022_metadata.json",
        "periods": data / "cb_coverage_periods_2025_metadata.json",
        "replication": data / "cb_coverage_replication_uncertainty_2024_metadata.json",
        "replication_preparation": data / "cb_coverage_periods_2024_metadata.json",
        "validation": data / "cb_coverage_validation_uncertainty_2022_metadata.json",
    }
    scopes = {key: json.loads(path.read_text()) for key, path in scope_paths.items()}
    validation = scopes["validation"]
    if (validation["fixed_CBs"], validation["late_outcome_records"], validation["late_PD_events"],
        validation["late_completion_events"]) != (68, 1306, 126, 786):
        raise ValueError("Coverage-validation scope changed; review before consolidating")
    for group in ["source_hashes", "output_hashes"]:
        for relative, expected in validation[group].items():
            if sha256((PROJECT / relative).read_bytes()).hexdigest() != expected:
                raise ValueError(f"Changed coverage-validation dependency: {relative}")
    replication = scopes["replication"]
    preparation = scopes["replication_preparation"]
    if (replication["season"], replication["main_CBs"], preparation["analysis_status"],
        replication["main_early_targets"], replication["main_late_targets"],
        replication["main_early_INTs"], replication["main_late_INTs"]) != (
            2024, 60, "validated_prespecified_comparison_scope", 2346, 2140, 47, 48):
        raise ValueError("2024 comparison scope changed; review before consolidating")
    for group in ["source_hashes", "output_hashes"]:
        for relative, expected in replication[group].items():
            if sha256((PROJECT / relative).read_bytes()).hexdigest() != expected:
                raise ValueError(f"Changed 2024 replication dependency: {relative}")
    if (scopes["routes"]["fixed_INT_cohort"], scopes["routes"]["fixed_period_cohort"],
        scopes["routes"]["outcome_records"], scopes["routes"]["outcome_CB_interceptions"],
        scopes["bridge"]["assigned_target_records"], scopes["bridge"]["actual_CB_interceptions"],
        scopes["periods"]["main_CBs"]) != (94, 68, 3652, 49, 3652, 49, 63):
        raise ValueError("Cohort scope changed; review the fixed evidence narrative before rebuilding")
    records = []

    def add(source_key, mask, year, label, n, scope, role):
        selected = tables[source_key].loc[mask]
        if len(selected) != 1:
            raise ValueError(f"Expected one saved result: {label}")
        row = selected.iloc[0]
        if "CBs" in row and row["CBs"] != n:
            raise ValueError(f"Saved cohort differs from evidence label: {label}")
        records.append({"season": year, "comparison": label, "CBs": n, "scope": scope,
                        "role": role, "statistic": "Pearson", "estimate": row["estimate"],
                        "credible_lower_95": row["credible_lower_95"],
                        "credible_upper_95": row["credible_upper_95"],
                        "valid_draws": int(row["valid_draws"]),
                        "source_file": str(sources[source_key].relative_to(PROJECT))})

    r = tables["routes"]
    p = tables["periods"]
    d = tables["depth"]
    add("routes", r.statistic.eq("INT correlation: broader-assignment score"), 2022,
        "Adjusted broader-assignment separation vs assigned-target INT rate", 94,
        "Weeks 1–9, same window", "Main tracking comparison")
    add("periods", p.comparison.eq("Early completion percentage vs later INT density") & p.method.eq("Pearson"),
        2025, "Early completion percentage vs later INT density", 63,
        "Weeks 1–9 predictor; weeks 10–18 outcome", "Main independent-season outcome-proxy comparison")
    add("depth", d.statistic.eq("Partial Pearson controlling early depth"), 2025,
        "Same association, partial correlation controlling early target depth", 63,
        "Same 2025 cohort and periods", "Exploratory sensitivity, not independent evidence")
    add("routes", r.statistic.eq("Period correlation: broader-assignment score"), 2022,
        "Broader-assignment separation: early vs late", 68,
        "Weeks 1–4 vs 5–9", "Measurement consistency")
    add("periods", p.comparison.eq("Completion percentage: early vs late") & p.method.eq("Pearson"),
        2025, "Completion percentage: early vs late", 63,
        "Weeks 1–9 vs 10–18", "Measurement consistency")
    add("periods", p.comparison.eq("INT density: early vs late") & p.method.eq("Pearson"),
        2025, "INT density: early vs late", 63,
        "Weeks 1–9 vs 10–18", "Outcome consistency diagnostic")
    rp, rd = tables["replication_periods"], tables["replication_depth"]
    add("replication_periods", rp.comparison.eq("Early completion percentage vs later INT density") & rp.method.eq("Pearson"),
        2024, "Early completion percentage vs later INT density", 60,
        "Weeks 1–9 predictor; weeks 10–18 outcome", "Same-method season replication, separate cohort")
    add("replication_depth", rd.statistic.eq("Partial Pearson controlling early depth"), 2024,
        "Same association, partial correlation controlling early target depth", 60,
        "Same 2024 cohort and periods", "Exploratory sensitivity, not independent evidence")
    add("replication_periods", rp.comparison.eq("Completion percentage: early vs late") & rp.method.eq("Pearson"),
        2024, "Completion percentage: early vs late", 60,
        "Weeks 1–9 vs 10–18", "Measurement consistency")
    add("replication_periods", rp.comparison.eq("INT density: early vs late") & rp.method.eq("Pearson"),
        2024, "INT density: early vs late", 60,
        "Weeks 1–9 vs 10–18", "Outcome consistency diagnostic")
    v = tables["validation"]
    for label in ["Early adjusted separation vs later PD rate",
                  "Early adjusted separation vs later completion percentage"]:
        add("validation", v.comparison.eq(label) & v.method.eq("Pearson"), 2022, label, 68,
            "Weeks 1–4 positioning; weeks 5–9 non-INT primary targets",
            "Exploratory measurement validation; same tracking season")
    ledger = pd.DataFrame(records)
    if ledger[["estimate", "credible_lower_95", "credible_upper_95"]].isna().any(axis=None):
        raise ValueError("Missing evidence values")
    ledger.to_csv(data / "research_evidence_summary.csv", index=False)

    def line(i):
        row = ledger.iloc[i]
        return f"{row['estimate']:.3f} [{row['credible_lower_95']:.3f}, {row['credible_upper_95']:.3f}]"

    opportunities = pd.read_parquet(sources["opportunities"])
    known = opportunities.loc[opportunities.charted_interception_worthy.notna()]
    worthy = int(known.charted_interception_worthy.sum())
    ints = int(known.actual_interception.sum())
    overlap = int((known.charted_interception_worthy & known.actual_interception).sum())
    if (len(opportunities), len(known), worthy, ints, overlap) != (18248, 18248, 738, 430, 375):
        raise ValueError("Opportunity source scope changed; review the narrative before rebuilding")
    t = tables["temporal"].set_index("reference")
    losses = {name: t.loc[name, "log_loss"] for name in ["Pooled", "Past passer INT", "Past passer worthy"]}
    influence = tables["replication_influence"]
    if len(influence) != 60 or not influence.pfr_player_id.is_unique:
        raise ValueError("Expected all 60 single-CB omission checks")
    omit_low, omit_high = influence.Pearson_without_CB.min(), influence.Pearson_without_CB.max()
    rank_persistence = rp.loc[rp.comparison.eq("INT density: early vs late") & rp.method.eq("Spearman")]
    if len(rank_persistence) != 1:
        raise ValueError("Missing rank persistence diagnostic")
    rank = rank_persistence.iloc[0]

    document = f'''# Cornerback Paradox: consolidated research evidence

**Research question:** Does interception rate identify strong cornerback coverage?

**Status:** reproducible exploratory findings across distinct data branches;
the broad question remains unresolved. This is an analytical checkpoint, not
article copy, a final CB ranking, or a claim that the working hypothesis is proven.

## Current interpretation

The 2022 tracking analysis found a near-zero observed association between the
contextual coverage proxy and assigned-target interception rate. The separate
2024 and 2025 outcome-proxy comparisons found weak negative associations, each
attenuated after controlling linearly for early target depth. The relevant raw
and partial association bands include zero. Completion percentage showed little
early/late consistency in 2024, limiting confidence in it as a stable coverage
measure. The planned 2024 checks are complete; the broader thesis remains open.

These analyses have not established a clear relationship between the selected
coverage proxies and interception rates in their defined samples. They also do
not establish that the relationship is absent, that interceptions are useless,
or that QB mistakes or luck explain most interceptions. The useful conclusion
is bounded: interception rates alone have not been validated here as a close
measure of coverage quality. Further claims depend on the measurement limits below.

## CB-level association evidence

All coefficients below are Pearson; brackets are conditional 95% Bayesian-bootstrap
bands from the saved analyses. Lower coverage-proxy values are the favorable
direction, so a negative coefficient is in the hypothesized direction.

| Analysis | Sample and measurement | Pearson [conditional 95% band] | Interpretation |
|---|---|---:|---|
| 2022 tracking, main | 94 CBs; weeks 1–9; adjusted broader-assignment separation vs actual CB INTs per recorded primary-or-secondary target | {line(0)} | Near-zero point association; uncertainty permits relationships in both directions |
| 2024 outcome proxy, main | 60 CBs; early completion percentage allowed vs later recorded INTs per 100 source targets | {line(6)} | Weak negative point association; band includes zero |
| 2024 early-depth sensitivity | Same 60 CBs; partial Pearson controlling early target-weighted aDOT | {line(7)} | Near-zero point association; substantial uncertainty remains |
| 2025 outcome proxy, main | 63 CBs; early completion percentage allowed vs later recorded INTs per 100 source targets | {line(1)} | Weak negative point association; band includes zero |
| 2025 early-depth sensitivity | Same 63 CBs; partial Pearson controlling early target-weighted aDOT | {line(2)} | Some observed attenuation; association remains uncertain |

Each partial result is a sensitivity on its season's same data, **not an additional
independent study**. The 2024 and 2025 windows repeat the same protocol, but players
recur across seasons; do not pool them as independent CB populations. The 2022
tracking and 2024/2025 outcome measures, definitions and timing also differ:
do not describe either outcome-proxy result as an exact tracking replication.
The main studies test rates/count ratios, not whether raw interception totals or
award leaderboards rank the universally best CBs.

## Measurement checks

| Check | CBs | Pearson [conditional 95% band] |
|---|---:|---:|
| 2022 broader separation score, early vs late | 68 | {line(3)} |
| 2024 completion percentage allowed, early vs late | 60 | {line(8)} |
| 2024 INT density, early vs late | 60 | {line(9)} |
| 2025 completion percentage allowed, early vs late | 63 | {line(4)} |
| 2025 INT density, early vs late | 63 | {line(5)} |

Positive coverage-proxy period associations can be encouraging measurement checks,
not proof of true ability. The near-zero 2024 completion-consistency estimate
is a limitation, not evidence that true CB ability itself lacks persistence.
No formal between-season consistency difference test has been performed.
The 2022 broader score was more consistent than a
targeted-only score on the same cohort; averaging more observations and reducing
selection are not separated. No latent-reliability correction is justified.
The 2025 INT persistence estimate is near zero with substantial uncertainty; no
formal paired test of a difference between the persistence correlations is reported.

Retain the 2024 rank result too: INT persistence Spearman is
{rank['estimate']:.4f} [{rank['credible_lower_95']:.4f}, {rank['credible_upper_95']:.4f}],
with a band above zero, while its Pearson band includes zero. This modest rank
association should not be erased by a claim of uniformly absent persistence or
promoted into a claim of strong predictive ability.

The 2024 main point association stays negative under every single-CB omission
({omit_low:.4f} to {omit_high:.4f}), matching Gavin's independent notebook check.
This rules out one CB being necessary for its observed negative sign, not
sampling uncertainty, source error or measurement bias. The 10/20/30-target
main-association Pearson values are −0.1793, −0.1651 and −0.1594; the main cohort
remains fixed at 20. Depth adjustment moves the point estimate close to zero,
but the partial-minus-raw band includes zero; no causal share explained is claimed.

The 2025 main point correlation stays negative under every single-CB omission
(−0.2359 to −0.1338). That addresses single-observation influence, not all sampling
uncertainty. Early completion percentage and early aDOT correlate at −0.6749.
The partial-minus-raw change is +0.0537 [−0.0525, 0.1351]; it is not a causal share
attributable to depth. The prespecified 10/20/30-target sensitivity cohorts are
reported in full; the 20-target main cohort is unchanged.

## Bounded 2022 positioning validation

The fixed 68-CB check relates early broader adjusted separation to later non-INT
primary-target outcomes, with an early-only reference refitted in every draw.

| Later outcome | Expected sign | Pearson [conditional 95% band] |
|---|---|---:|
| Recorded PD per 100 non-INT primary targets | Negative | {line(10)} |
| Completion percentage on non-INT primary targets | Positive | {line(11)} |

Both point signs agree with the expected directions. The PD band is below zero;
its Spearman band is also below zero. Both completion bands include zero.
This provides some support through later recorded disruption and inconclusive
evidence through completions. It supports a provisional positioning interpretation,
not a complete CB grade or proof of the INT thesis. Both outcomes share a selected
target denominator, and this is the same historical season, not an independent
validation study. No formal PD-versus-INT correlation difference is claimed.

All 1,000 draws are valid for both correlation methods. Ten draws have negative
early reference predictions, at most two rows per draw, retained without clipping.
The numerical exercise now ends as specified; no new controls or cutoffs are
selected from these results. The next work is final synthesis of the completed
exploratory scope, with broader responsibility/causal questions labeled future work.

## 2023 throw-level context: a different question

The defined full-season PBP/FTN universe contains {len(opportunities):,} eligible
attempts in {opportunities.game_id.nunique()} games. It includes all defensive
positions, not only CBs, and retains attempts without tracking. Charting is
**FTN Data via nflverse**; the worthy flag is a retrospective judgment.

- Charted-worthy throws: {worthy:,}; actual INTs: {ints:,}; overlap: {overlap:,}.
- P(INT given worthy) = {overlap}/{worthy} = {100 * overlap / worthy:.2f}%.
- P(worthy given INT) = {overlap}/{ints} = {100 * overlap / ints:.2f}%.

Those percentages have different denominators. Neither identifies the fraction
of interceptions caused by QB mistakes. A worthy throw without an INT is not
automatically a dropped pick; an unflagged INT is not automatically exceptional
CB skill. The charting rubric does not independently adjudicate causal fault or
guarantee independence from the observed outcome.

The retrospective temporal check froze references from weeks 1–9 and scored
weeks 10–18. Pooled log loss was {losses['Pooled']:.6f}, versus
{losses['Past passer INT']:.6f} for past passer INT and
{losses['Past passer worthy']:.6f} for past passer worthy. Neither fixed passer
reference improved observed loss; the worthy-reference change band included zero.
Keep pooled as the benchmark in that comparison. This does not show that all
passer models would fail or that passers do not matter. It supplies no validated
individual-CB expected-INT adjustment.

## 2022 charted-context bridge

All 3,652 target records for the fixed 94-CB cohort joined to charting, with 49
actual CB INT credits verified against PBP. Of those credits, 44 carry the worthy
flag. There are 265 flagged assignment records, but only 3,562 distinct plays;
shared assignments can repeat a play-level flag without giving each CB an exclusive
opportunity. The pooled 44/265 figure is therefore not comparable to the all-defender
2023 throw-level conversion rate as though they measured the same event.

Ten CBs have zero flagged records, 65 have one to four, 19 have five to nine,
and none has ten. Keep this as pooled context. Do not build stable per-CB
conversion rankings or causal skill/luck adjustments from those counts.

## What remains before stronger claims

1. **Coverage measurement and scope:** separation, completion outcomes and average
   depth are proxies. No complete measure of the best CBs has been established.
   The 2022 window is nine weeks; the 2024/2025 outcome proxy is coarse and only partly
   contextualized. Receiver quality, QB, scheme, role and target selection remain.
2. **Independent tracking replication:** 2023 responsibility labels are unavailable.
   The movement model improves source agreement but struggles with wide primary
   distances; case plots also raise unresolved source-label ambiguity. No automatic
   relabeling was performed. Timing equivalence between editions is not established.
   The reserved 2022 assignment-model final test remains unscored.
3. **Source coverage and credit:** the 2025 CB source covers 268 of 272 games and
   is not a census of every CB appearance. Two player-games have completions plus
   INTs exceeding targets; eight have positive yards with zero completions; 171
   have missing yards. Values were retained, not corrected by assumption. Later
   INT density is a source ratio, not a verified assigned-target probability.
   For 2024, the matched candidate pool spans 267 of 272 upstream games. The
   validated comparison scope retains six count-partition warnings, four yardage
   warnings and 67 missing-yardage rows. Three unresolved exposure contradictions
   outside every prespecified cohort still block an unrestricted season table.
4. **Current-season extension:** the 2026 candidate exposure discrepancies remain
   unresolved; those data are not silently promoted into the analytical tables.
5. **Inference:** conditional game-weight bands do not solve sparse INT counts,
   source error, selected cohorts, missing appearances or cross-game dependence.
   Exploratory diagnostics and sensitivities are labeled; no equivalence test or
   causal decomposition has been established.

The present work supports a carefully scoped exploratory research account. The
original broad question remains open; stronger claims require progress on these
specific measurement and validation gaps. Adding years without comparable
measurements does not by itself resolve them.

## Source map and reproduction

- [2022 broader-route results](route_measurement_results_2022.md): main tracking
  comparison and its revised uncertainty; the targeted-only pilot is historical.
- [2023 opportunity results](interception_opportunity_results_2023.md): counts,
  passer summaries, descriptive bands and temporal comparison.
- [2022 CB context bridge](cb_opportunity_bridge_2022.md): aligned assignments,
  player credit and sparse individual support.
- [2025 results](coverage_outcomes_2025_results.md): raw comparison, all specified
  thresholds, influence diagnostics and the single depth sensitivity.
- [2024 replication results](coverage_replication_2024_results.md): same-method
  60-CB comparison, conditional uncertainty, thresholds and influence checks;
  [source audit](coverage_replication_2024_preparation.md) retains unresolved rows.
- [2022 positioning validation](coverage_validation_2022_results.md): early score
  versus later non-INT PD and completion outcomes; completed bounded check.
- [Assignment movement results](assignment_movement_results.md) and
  [case-review packet](assignment_case_review_2022.md): unresolved attribution gate.
- [2026 data-quality review](data_quality_2026.md): unpublished candidate issues.
- [Numeric CB evidence ledger](../data/processed/research_evidence_summary.csv):
  twelve labeled Pearson comparisons with source-file references; not pooled analysis data.

Regenerate this ledger and note with
`uv run --locked python scripts/build_evidence_summary.py`. It reads saved outputs,
fits no models, and changes no source data or notebooks. Notebook 02 contains the
analyst's 2025 work, 04 the broader 2022 work, 07 the 2023 supplement and 08 the
2024 same-method replication; notebook 09 contains the bounded positioning validation. Keep the
question, unit, numerator, denominator, cohort, point result and uncertainty
visible when interpreting or handing these results to writing/marketing.
'''
    (PROJECT / "docs/research_evidence_summary.md").write_text(document)
    metadata = {"models_fitted": False, "source_data_changed": False,
                "coefficients_pooled": False, "numeric_ledger_rows": len(ledger),
                "source_hashes": {str(path.relative_to(PROJECT)): sha256(path.read_bytes()).hexdigest()
                                  for path in [*sources.values(), *scope_paths.values()]},
                "builder_sha256": sha256((PROJECT / "scripts/build_evidence_summary.py").read_bytes()).hexdigest()}
    (data / "research_evidence_summary_metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
    print(ledger[["season", "comparison", "CBs", "estimate", "credible_lower_95", "credible_upper_95"]].to_string(index=False))
    print("Saved evidence summary and source-backed numeric ledger; no new analyses fitted.")


if __name__ == "__main__":
    build()
