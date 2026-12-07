"""Temporal INT, exposure, fixed separation tails and paired count/rate checks.

One shared positive game-weight draw refits all three positioning references.
The original 94/68 cohorts stay fixed. An opportunity-defined sensitivity uses
50 early measured assignments and 50 later known-target-status assignments,
without imposing a minimum number of targets. No cutoffs are chosen by results.
"""

import json

import numpy as np
import pandas as pd

from coverage_route_uncertainty import _RouteEngine
from coverage_period_uncertainty_2025 import correlation
from study_config import DRAWS, SEED, RECEIVER_SMOOTHING, TAIL_RESIDUAL_YARDS, OPPORTUNITY_MINIMUM
from study_provenance import fingerprint
from validate_assignment_rules import PROJECT


def association(x, y, method):
    x, y = np.asarray(x, float), np.asarray(y, float)
    if len(x) < 3 or not np.isfinite(x).all() or not np.isfinite(y).all():
        return np.nan
    return float(correlation(x, y, method))


def aggregate(rows, ids, games, values, weights):
    cb = ids.get_indexer(rows.cb_id)
    game = games.get_indexer(rows.gameId)
    if (game < 0).any():
        raise ValueError("Rows outside declared game universe")
    keep = cb >= 0
    val = np.asarray(values, float)
    if val.ndim == 1:
        val = val[:, None]
    return np.column_stack([np.bincount(cb[keep], weights=weights[game[keep]]*v[keep],
                                       minlength=len(ids)) for v in val.T])


def divide(a, b):
    return np.divide(a, b, out=np.full_like(np.asarray(a, float), np.nan), where=b > 0)


class PositioningStudy:
    def __init__(self, routes, assignments, targets, original_ids, period_ids, participation):
        self.routes, self.assignments, self.targets = routes, assignments, targets
        self.participation = participation
        self.ids = pd.Index(sorted(routes.cb_id.unique()), name="cb_id")
        self.games = pd.Index(sorted(set(assignments.gameId) | set(targets.gameId) | set(participation.gameId)))
        if not routes.week.between(1, 9).all() or not routes.passResult.isin(["C", "I"]).all():
            raise ValueError("Non-INT positioning reference scope changed")
        self.engines = {window: _RouteEngine(rows, RECEIVER_SMOOTHING) for window, rows in [
            ("full", routes), ("early", routes.loc[routes.week.le(4)]),
            ("late", routes.loc[routes.week.ge(5)])]}
        self.period_games = {key: pd.Index(sorted(rows.gameId.unique())) for key, rows in [
            ("early", assignments.loc[assignments.week.le(4)]),
            ("late", assignments.loc[assignments.week.ge(5)])]}
        if set(self.period_games["early"]) & set(self.period_games["late"]):
            raise ValueError("Overlapping temporal games")
        early_n = routes.loc[routes.week.le(4)].groupby("cb_id").size()
        late_n = assignments.loc[assignments.week.ge(5) & assignments.assignment_targeted.notna()].groupby("cb_id").size()
        opportunity_ids = self.ids[(early_n.reindex(self.ids, fill_value=0).ge(OPPORTUNITY_MINIMUM)
                                   & late_n.reindex(self.ids, fill_value=0).ge(OPPORTUNITY_MINIMUM))]
        self.cohorts = {"original_94": pd.Index(original_ids), "original_period_68": pd.Index(period_ids),
                        "opportunity_50": opportunity_ids}
        for ids in self.cohorts.values():
            if not ids.is_unique or (self.ids.get_indexer(ids) < 0).any():
                raise ValueError("Invalid fixed comparison membership")

    def evaluate(self, weights):
        table = pd.DataFrame(index=self.ids)
        negatives = {}
        for window, engine in self.engines.items():
            gw = weights[self.games.get_indexer(engine.game_ids)]
            gw = gw * len(gw) / gw.sum()
            row_weights, reference, residual = engine.engine.row_statistics(gw)
            cb = self.ids.get_indexer(engine.rows.cb_id)
            denominator = np.bincount(cb, weights=row_weights, minlength=len(self.ids))
            mean = np.bincount(cb, weights=row_weights*residual, minlength=len(self.ids))
            tail = np.bincount(cb, weights=row_weights*(residual > TAIL_RESIDUAL_YARDS), minlength=len(self.ids))
            table[f"{window}_assignments"] = denominator
            table[f"{window}_mean"] = divide(mean, denominator)
            table[f"{window}_tail_pct"] = 100*divide(tail, denominator)
            negatives[window] = int((reference < 0).sum())
        for window, mask in [("full", np.ones(len(self.targets), bool)), ("late", self.targets.week.ge(5))]:
            rows = self.targets.loc[mask]
            values = np.column_stack([np.ones(len(rows)), rows.hadInterception])
            counts = aggregate(rows, self.ids, self.games, values, weights)
            table[f"{window}_targets"], table[f"{window}_INTs"] = counts.T
            table[f"{window}_INT_rate"] = 100*divide(counts[:, 1], counts[:, 0])
            pass_rows = self.participation if window == "full" else self.participation.loc[self.participation.week.ge(5)]
            pass_counts = aggregate(pass_rows, self.ids, self.games,
                np.column_stack([np.ones(len(pass_rows)), pass_rows.hadInterception]), weights)
            table[f"{window}_pass_participations"], table[f"{window}_all_credited_INTs"] = pass_counts.T
            primary_ci = rows.loc[rows.primary_target & rows.passResult.isin(["C", "I"])]
            ci_counts = aggregate(primary_ci, self.ids, self.games,
                np.column_stack([np.ones(len(primary_ci)), primary_ci.passDefensed,
                                 primary_ci.passResult.eq("C").astype(float)]), weights)
            table[f"{window}_non_INT_primary_targets"] = ci_counts[:, 0]
            table[f"{window}_PD_rate"] = 100*divide(ci_counts[:, 1], ci_counts[:, 0])
            table[f"{window}_completion_pct"] = 100*divide(ci_counts[:, 2], ci_counts[:, 0])
        later = self.assignments.loc[self.assignments.week.ge(5)]
        known = later.assignment_targeted.notna()
        target = later.assignment_targeted.eq(True).fillna(False)
        vals = np.column_stack([np.ones(len(later)), known.astype(float), target.astype(float), (~known).astype(float)])
        counts = aggregate(later, self.ids, self.games, vals, weights)
        table["late_primary_assignments"], table["late_known_assignments"], table["late_primary_targets"], table["late_unknown_assignments"] = counts.T
        table["late_target_pct_known"] = 100*divide(counts[:, 2], counts[:, 1])
        table["late_target_pct_lower"] = 100*divide(counts[:, 2], counts[:, 0])
        table["late_target_pct_upper"] = 100*divide(counts[:, 2]+counts[:, 3], counts[:, 0])
        return table, negatives

    def specifications(self, point):
        specs = []
        for cohort in self.cohorts:
            scopes = ["full"] if cohort == "original_94" else ["late"]
            for outcome_window in scopes:
                score_window = "full" if outcome_window == "full" else "early"
                for measure in ["mean", "tail_pct"]:
                    for outcome in [f"{outcome_window}_INT_rate", f"{outcome_window}_INTs", f"{outcome_window}_all_credited_INTs"]:
                        specs.append((cohort, f"{score_window}_{measure}", outcome, "correlation", "negative"))
                specs.append((cohort, f"{score_window}_mean", outcome_window, "rate_minus_count_alignment", "positive"))
                for outcome, direction in [(f"{outcome_window}_PD_rate", "negative"),
                                           (f"{outcome_window}_completion_pct", "positive")]:
                    specs.append((cohort, f"{score_window}_mean", outcome, "correlation", direction))
                specs.append((cohort, f"{score_window}_mean", outcome_window, "PD_minus_INT_correlation", "negative"))
            if cohort != "original_94":
                for outcome in ["late_target_pct_known", "late_target_pct_lower", "late_target_pct_upper"]:
                    specs.append((cohort, "early_mean", outcome, "correlation", "positive"))
                specs.append((cohort, "early_tail_pct", "late_tail_pct", "correlation", "positive"))
        # Fix estimable memberships once, never discard undefined bootstrap draws
        # by changing which players contribute to an individual comparison.
        definitions = []
        for cohort, x, y, kind, direction in specs:
            ids = self.cohorts[cohort]
            if kind == "correlation":
                needed = [x, y]
            elif kind == "PD_minus_INT_correlation":
                needed = [x, f"{y}_PD_rate", f"{y}_INT_rate"]
            else:
                needed = [x, f"{y}_INT_rate", f"{y}_INTs"]
            eligible = point.reindex(ids)[needed].notna().all(axis=1)
            for method in ["Pearson", "Spearman"]:
                definitions.append({"cohort": cohort, "predictor": x, "outcome": y, "kind": kind,
                    "expected_direction": direction, "method": method, "ids": ids[eligible],
                    "cohort_CBs": len(ids), "CBs": int(eligible.sum()), "excluded_without_denominator": int((~eligible).sum())})
        return definitions

    @staticmethod
    def statistics(table, definitions):
        result = []
        for definition in definitions:
            d = definition
            subset = table.reindex(d["ids"])
            x = subset[d["predictor"]]
            if d["kind"] == "correlation":
                value = association(x, subset[d["outcome"]], d["method"])
            elif d["kind"] == "PD_minus_INT_correlation":
                value = (association(x, subset[f"{d['outcome']}_PD_rate"], d["method"])
                         - association(x, subset[f"{d['outcome']}_INT_rate"], d["method"]))
            else:
                # Original-plan B is -mean residual, so higher means tighter.
                value = (association(-x, subset[f"{d['outcome']}_INT_rate"], d["method"])
                         - association(-x, subset[f"{d['outcome']}_INTs"], d["method"]))
            result.append(value)
        return np.asarray(result)


def run(repetitions=DRAWS, seed=SEED, progress_every=100):
    fingerprints = fingerprint("positioning")
    source = PROJECT / "data/staging/study_completion_2022"
    routes, assignments, targets, cohort, periods, participation = [pd.read_parquet(source / f"{n}.parquet")
        for n in ["routes", "assignments", "targets", "cohort", "period_cohort", "participation"]]
    engine = PositioningStudy(routes, assignments, targets, cohort.cb_id, periods.cb_id, participation)
    point, negative = engine.evaluate(np.ones(len(engine.games)))
    definitions = engine.specifications(point)
    values = engine.statistics(point, definitions)
    # Guard comparability with the already completed main tracking analysis.
    main = next(i for i, d in enumerate(definitions) if d["cohort"] == "original_94" and
                d["predictor"] == "full_mean" and d["outcome"] == "full_INT_rate" and d["method"] == "Pearson")
    np.testing.assert_allclose(values[main], -.047235, atol=1e-6)
    np.testing.assert_allclose(point.reindex(periods.cb_id).early_mean, periods.early_adjusted_separation, atol=1e-10)
    rng = np.random.default_rng(seed)
    draws = np.full((repetitions, len(definitions)), np.nan)
    # Per-player bands are measurements, not a ranking or posterior true ability.
    player_columns = ["full_mean", "full_tail_pct", "early_mean", "early_tail_pct", "late_mean", "late_tail_pct",
                      "late_target_pct_known", "late_target_pct_lower", "late_target_pct_upper"]
    player_draws = np.empty((repetitions, len(point), len(player_columns)))
    neg_draws = {k: 0 for k in negative}
    for i in range(repetitions):
        weights = np.ones(len(engine.games))
        for games in engine.period_games.values():
            weights[engine.games.get_indexer(games)] = rng.dirichlet(np.ones(len(games))) * len(games)
        current, neg = engine.evaluate(weights)
        draws[i] = engine.statistics(current, definitions)
        player_draws[i] = current[player_columns]
        for key in neg:
            neg_draws[key] += int(neg[key] > 0)
        if progress_every and (i+1) % progress_every == 0:
            print(f"Positioning extensions {i+1}/{repetitions}", flush=True)
    records = []
    for j, d in enumerate(definitions):
        valid = np.isfinite(draws[:, j])
        lower, upper = np.quantile(draws[valid, j], [.025, .975]) if valid.any() else [np.nan, np.nan]
        records.append({k: v for k, v in d.items() if k != "ids"} | {
            "estimate": values[j], "credible_lower_95": lower, "credible_upper_95": upper,
            "valid_draws": int(valid.sum()), "undefined_draws": int((~valid).sum())})
    result = pd.DataFrame(records)
    player_records = []
    for j, cb_id in enumerate(point.index):
        for k, measure in enumerate(player_columns):
            sampled = player_draws[:, j, k]
            valid = np.isfinite(sampled)
            lower, upper = np.quantile(sampled[valid], [.025, .975]) if valid.any() else [np.nan, np.nan]
            player_records.append({"cb_id": int(cb_id), "measurement": measure, "estimate": point.loc[cb_id, measure],
                "credible_lower_95": lower, "credible_upper_95": upper, "valid_draws": int(valid.sum())})
    out = PROJECT / "data/processed/study_completion_2022"
    out.mkdir(parents=True, exist_ok=True)
    result.to_csv(out / "positioning_associations.csv", index=False)
    point.reset_index().to_parquet(out / "positioning_by_cb.parquet", index=False)
    pd.DataFrame(player_records).to_csv(out / "positioning_measurement_intervals.csv", index=False)
    pd.DataFrame(draws).rename_axis("draw").reset_index().to_parquet(out / "positioning_draws.parquet", index=False)
    pd.DataFrame([{k: v for k, v in d.items() if k != "ids"} | {"statistic_id": i, "cb_id": int(cb)}
                  for i, d in enumerate(definitions) for cb in d["ids"]]).to_csv(out / "positioning_memberships.csv", index=False)
    np.savez_compressed(out / "positioning_measurement_draws.npz", draws=player_draws,
                        cb_ids=point.index.to_numpy(), measurements=np.array(player_columns))
    metadata = {"analysis_fingerprints": fingerprints, "draws": repetitions, "seed": seed, "tail_residual_yards_strictly_above": TAIL_RESIDUAL_YARDS,
        "cohorts": {k: [int(x) for x in ids] for k, ids in engine.cohorts.items()},
        "negative_point_references": negative, "draws_with_negative_references": neg_draws,
        "method": "Positive independent-period Dirichlet game weights; all positioning references refitted",
        "limitations": ["Exploratory, conditional on observed assignments and fixed cohorts.",
            "Targeting denominator is recorded primary assignments, not all coverage snaps.",
            "Target-status bounds put all unknown labels at zero or one; missing assignments are outside these bounds.",
            "A residual above five yards is a fixed tail diagnostic, not a verified blown assignment.",
            "Original cohorts were selected partly on target counts; opportunity cohort is a sensitivity.",
            "Bands do not generate unobserved rare events or resolve source error/cross-game dependence."]}
    (out / "positioning_metadata.json").write_text(json.dumps(metadata, indent=2)+"\n")
    return result


if __name__ == "__main__":
    print(run().to_string(index=False))
