"""Expose receiver difficulty and expand the 2022 cohort by coverage exposure.

Frozen exploratory extension before new correlations: >=50 measured non-INT
recorded assignments is main; 100/200 are sensitivity thresholds. Keep original
94-CB results as a control. Never manufacture a rate for zero assigned targets.
Refit the unchanged reference with 1,000 shared positive game-weight draws.
This adds players within 2022, not an independent tracking season or new events.
"""

from hashlib import sha256
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from coverage_route_uncertainty import _RouteEngine
from study_positioning import aggregate, association, divide
from study_config import DRAWS, SEED
from study_provenance import verify_fingerprint
from validate_assignment_rules import PROJECT

THRESHOLDS = (50, 100, 200)


def receiver_reference_audit(rows):
    """Validate other-CB support and expose raw within-receiver comparisons."""
    r = rows.copy()
    total = r.groupby(["assigned_receiver_id", "pff_manZone"]).cb_id.transform("size")
    own = r.groupby(["cb_id", "assigned_receiver_id", "pff_manZone"]).cb_id.transform("size")
    np.testing.assert_allclose(r.route_reference_n, total-own, atol=1e-12)
    n = r.groupby("assigned_receiver_id").cb_id.transform("size")
    own_n = r.groupby(["cb_id", "assigned_receiver_id"]).cb_id.transform("size")
    sums = r.groupby("assigned_receiver_id").release_separation_yards.transform("sum")
    own_sums = r.groupby(["cb_id", "assigned_receiver_id"]).release_separation_yards.transform("sum")
    r["other_CB_receiver_raw_records"] = n-own_n
    r["other_CB_receiver_raw_mean"] = (sums-own_sums)/(n-own_n).where((n-own_n).gt(0))
    np.testing.assert_allclose(r.release_separation_yards-r.route_expected_separation,
                               r.route_adjusted_separation, atol=1e-12)
    return r


def run(repetitions=DRAWS, seed=SEED):
    if repetitions < 2:
        raise ValueError("Need at least two draws")
    source = PROJECT/"data/staging/study_completion_2022"
    previous = PROJECT/"data/processed/study_completion_2022"
    verify_fingerprint(json.loads((previous/"positioning_metadata.json").read_text()))
    prepared = json.loads((source/"metadata.json").read_text())
    for path, expected in prepared["output_hashes"].items():
        if sha256((PROJECT/path).read_bytes()).hexdigest() != expected:
            raise ValueError(f"Changed prepared output: {path}")
    routes = receiver_reference_audit(pd.read_parquet(source/"routes.parquet"))
    targets, participation, original = [pd.read_parquet(source/f"{name}.parquet") for name in ["targets", "participation", "cohort"]]
    engine = _RouteEngine(routes, smoothing=10)
    ids = pd.Index(engine.cb_ids, name="cb_id")
    games = pd.Index(sorted(engine.game_ids))
    early_games = pd.Index(sorted(routes.loc[routes.week.le(4), "gameId"].unique()))
    late_games = pd.Index(sorted(routes.loc[routes.week.ge(5), "gameId"].unique()))
    exposure = routes.groupby("cb_id").size().reindex(ids)
    cohorts = {"original_94": pd.Index(original.cb_id)} | {f"coverage_{n}": ids[exposure.ge(n)] for n in THRESHOLDS}
    def evaluate(weights):
        row_w, reference, residual = engine.engine.row_statistics(weights[games.get_indexer(engine.game_ids)])
        r = engine.rows
        codes = ids.get_indexer(r.cb_id)
        n = np.bincount(codes, weights=row_w, minlength=len(ids))
        raw = divide(np.bincount(codes, weights=row_w*engine.engine.y, minlength=len(ids)), n)
        adjusted = divide(np.bincount(codes, weights=row_w*residual, minlength=len(ids)), n)
        matched = aggregate(targets, ids, games, np.column_stack([np.ones(len(targets)), targets.hadInterception]), weights)
        all_credit = aggregate(participation, ids, games, participation.hadInterception, weights)[:, 0]
        ci = targets.loc[targets.primary_target & targets.passResult.isin(["C", "I"])]
        counts = aggregate(ci, ids, games, np.column_stack([np.ones(len(ci)), ci.passDefensed]), weights)
        table = pd.DataFrame({"assignments": n, "raw_mean_separation": raw,
            "expected_mean_separation": raw-adjusted, "adjusted_mean_separation": adjusted,
            "assigned_targets": matched[:, 0], "assigned_INTs": matched[:, 1],
            "assigned_INT_rate": 100*divide(matched[:, 1], matched[:, 0]),
            "all_credited_INTs": all_credit, "non_INT_PD_rate": 100*divide(counts[:, 1], counts[:, 0])}, index=ids)
        return table, int((reference < 0).sum())
    point, negative = evaluate(np.ones(len(games)))
    original_score = pd.read_parquet(previous/"positioning_by_cb.parquet").set_index("cb_id").full_mean
    np.testing.assert_allclose(point.adjusted_mean_separation, original_score.reindex(ids), atol=1e-10)
    definitions = []
    for name, cohort in cohorts.items():
        for outcome in ["assigned_INT_rate", "all_credited_INTs", "non_INT_PD_rate"]:
            eligible = point.reindex(cohort)[outcome].notna()
            for method in ["Pearson", "Spearman"]:
                for statistic in ["adjusted_correlation", "raw_correlation", "adjusted_minus_raw"]:
                    definitions.append({"cohort": name, "outcome": outcome, "method": method, "statistic": statistic,
                        "cohort_CBs": len(cohort), "CBs": int(eligible.sum()), "ids": cohort[eligible]})
    def statistics(table):
        result = []
        for d in definitions:
            part = table.reindex(d["ids"])
            a = association(part.adjusted_mean_separation, part[d["outcome"]], d["method"])
            r = association(part.raw_mean_separation, part[d["outcome"]], d["method"])
            result.append({"adjusted_correlation": a, "raw_correlation": r, "adjusted_minus_raw": a-r}[d["statistic"]])
        return np.array(result)
    estimates = statistics(point)
    sampled = np.empty((repetitions, len(definitions)))
    measurements = ["raw_mean_separation", "expected_mean_separation", "adjusted_mean_separation"]
    player_draws = np.empty((repetitions, len(ids), len(measurements)))
    rng = np.random.default_rng(seed)
    negative_draws = 0
    for i in range(repetitions):
        weights = np.ones(len(games))
        for group in [early_games, late_games]:
            weights[games.get_indexer(group)] = rng.dirichlet(np.ones(len(group)))*len(group)
        current, nnegative = evaluate(weights)
        sampled[i] = statistics(current)
        player_draws[i] = current[measurements]
        negative_draws += int(nnegative > 0)
        if (i+1) % 100 == 0:
            print(f"Expanded coverage cohort {i+1}/{repetitions}", flush=True)
    output = PROJECT/"data/processed/study_receiver_context_2022"
    output.mkdir(parents=True, exist_ok=True)
    records = []
    for j, d in enumerate(definitions):
        valid = np.isfinite(sampled[:, j])
        lower, upper = np.quantile(sampled[valid, j], [.025, .975]) if valid.any() else [np.nan, np.nan]
        records.append({k: v for k, v in d.items() if k != "ids"} | {
            "estimate": estimates[j], "credible_lower_95": lower, "credible_upper_95": upper,
            "valid_draws": int(valid.sum()), "undefined_draws": int((~valid).sum())})
    pd.DataFrame(records).to_csv(output/"expanded_cohort_associations.csv", index=False)
    pd.DataFrame(sampled).to_parquet(output/"expanded_cohort_draws.parquet", index=False)
    point.reset_index().to_csv(output/"coverage_context_by_CB.csv", index=False)
    intervals = []
    for j, cb in enumerate(ids):
        for k, measure in enumerate(measurements):
            lo, hi = np.quantile(player_draws[:, j, k], [.025, .975])
            intervals.append({"cb_id": cb, "measurement": measure, "estimate": point.loc[cb, measure],
                              "credible_lower_95": lo, "credible_upper_95": hi})
    pd.DataFrame(intervals).to_csv(output/"coverage_context_intervals.csv", index=False)
    matchups = routes.groupby(["cb_id", "cb_name", "assigned_receiver_id", "assigned_receiver_name"]).agg(
        assignments=("playId", "size"), games=("gameId", "nunique"),
        raw_separation=("release_separation_yards", "mean"),
        expected_separation=("route_expected_separation", "mean"),
        adjusted_separation=("route_adjusted_separation", "mean"),
        receiver_correction=("route_receiver_correction", "mean"),
        other_CB_receiver_mean=("other_CB_receiver_raw_mean", "mean"),
        minimum_other_CB_context_support=("route_reference_n", "min")).reset_index()
    matchups["at_least_ten_recorded_assignments"] = matchups.assignments.ge(10)
    matchups.to_csv(output/"receiver_CB_matchup_context.csv", index=False)
    receiver = routes.groupby(["assigned_receiver_id", "assigned_receiver_name"]).agg(
        assignments=("playId", "size"), CBs=("cb_id", "nunique"),
        raw_mean_separation=("release_separation_yards", "mean"),
        mean_receiver_correction=("route_receiver_correction", "mean")).reset_index()
    receiver.to_csv(output/"receiver_context_support.csv", index=False)
    support = []
    for name, cohort in cohorts.items():
        t = point.reindex(cohort)
        support.append({"cohort": name, "CBs": len(cohort), "CBs_with_positive_target_denominator": int(t.assigned_targets.gt(0).sum()),
            "assignments": int(t.assignments.sum()), "assigned_targets": int(t.assigned_targets.sum()),
            "assigned_INTs": int(t.assigned_INTs.sum()), "all_credited_INTs": int(t.all_credited_INTs.sum()),
            "original_94_overlap": int(cohort.isin(original.cb_id).sum())})
    pd.DataFrame(support).to_csv(output/"expanded_cohort_support.csv", index=False)
    figdir = PROJECT/"reports/figures/study_receiver_context_2022"
    figdir.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(7, 4.5), layout="constrained")
    p = point.reindex(cohorts["coverage_50"])
    ax.scatter(p.expected_mean_separation, p.raw_mean_separation, color="#147d92", alpha=.7)
    limits = [min(p.expected_mean_separation.min(), p.raw_mean_separation.min()), max(p.expected_mean_separation.max(), p.raw_mean_separation.max())]
    ax.plot(limits, limits, color="#89939a", ls="--")
    ax.set(xlabel="Mean reference separation (receiver and situation adjusted)", ylabel="Mean observed separation (yards)",
           title="Below the line: tighter than the matchup reference")
    for suffix in ["png", "svg"]:
        fig.savefig(figdir/f"matchup_reference.{suffix}", dpi=180)
    plt.close(fig)
    metadata = {"season": 2022, "weeks": [1, 9], "draws": repetitions, "seed": seed,
        "coverage_thresholds": list(THRESHOLDS), "main_coverage_threshold": 50,
        "support": support, "point_negative_references": negative, "draws_with_negative_references": negative_draws,
        "other_CB_receiver_context_count_checks_passed": True,
        "source_hashes": {str(p.relative_to(PROJECT)): sha256(p.read_bytes()).hexdigest() for p in [
            source/"routes.parquet", source/"targets.parquet", source/"participation.parquet", source/"cohort.parquet",
            PROJECT/"scripts/study_receiver_context.py", PROJECT/"scripts/coverage_route_uncertainty.py"]},
        "limitations": ["Expanded players are from the same 2022 window; sparse INT event support grows much less than player count.",
            "Receiver reference is season/window/context-specific, not a career-average nearest-defender or receiving-yard baseline.",
            "Expected mean includes receiver, route, scheme and depth; its full adjustment is not attributable solely to receiver quality.",
            "Other-CB raw receiver means are descriptive; the score uses the context-adjusted, pooled receiver correction.",
            "Per-matchup summaries are sparse descriptions, not independent CB-versus-WR ability estimates.",
            "JSN examples belong to later seasons; they are not inserted into the 2022 sample.",
            "Game-weight bands condition on source support, reference and fixed cohorts."]}
    (output/"metadata.json").write_text(json.dumps(metadata, indent=2)+"\n")
    return pd.DataFrame(support)


if __name__ == "__main__":
    print(run().to_string(index=False))
