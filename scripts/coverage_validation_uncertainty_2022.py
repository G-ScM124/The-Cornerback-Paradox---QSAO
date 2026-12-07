"""Fixed-cohort uncertainty for early positioning versus later non-INT outcomes."""

from hashlib import sha256
import json

import numpy as np
import pandas as pd

from coverage_period_uncertainty_2025 import correlation
from coverage_route_uncertainty import _RouteEngine
from validate_assignment_rules import PROJECT


COMPARISONS = [
    ("PD", "Early adjusted separation vs later PD rate", "negative"),
    ("completion", "Early adjusted separation vs later completion percentage", "positive"),
]


class ValidationEngine:
    def __init__(self, early, later, ids):
        self.ids = pd.Index(ids, name="cb_id")
        if not self.ids.is_unique or len(self.ids) < 3:
            raise ValueError("Need a fixed cohort of at least three unique CBs")
        if not early.season.eq(2022).all() or not early.week.between(1, 4).all():
            raise ValueError("Early reference must be 2022 weeks 1–4 only")
        if not early.passResult.isin(["C", "I"]).all() or not early.candidate_usable.all():
            raise ValueError("Use the unchanged eligible non-INT early reference")
        if early.duplicated(["gameId", "playId", "cb_id"]).any() or later.duplicated(["gameId", "playId", "cb_id"]).any():
            raise ValueError("Duplicate CB-play rows")
        if not later.week.between(5, 9).all() or not later.passResult.isin(["C", "I"]).all():
            raise ValueError("Later outcomes must be weeks 5–9 C/I primary targets")
        if not later.cb_id.isin(self.ids).all() or not later.primary_matchup_targeted.eq(True).all():
            raise ValueError("Later outcomes changed fixed-cohort primary-target scope")
        if not later.playNullifiedByPenalty.eq("N").all() or not later.hadInterception.eq(0).all():
            raise ValueError("Later outcomes include nullified/unknown plays or INT credit")
        if not later.passDefensed.isin([0, 1]).all() or (later.passResult.eq("C") & later.passDefensed.eq(1)).any():
            raise ValueError("Invalid later PD credit")
        self.early = _RouteEngine(early, smoothing=10)
        self.take = self.early.cb_ids.get_indexer(self.ids)
        self.late_games = pd.Index(sorted(later.gameId.unique()), name="gameId")
        if (self.take < 0).any() or set(self.early.game_ids) & set(self.late_games):
            raise ValueError("Missing early CB support or overlapping period games")
        work = later.copy()
        work["completion"] = work.passResult.eq("C").astype(int)
        observed = work.groupby(["gameId", "cb_id"]).agg(
            targets=("playId", "size"), PD=("passDefensed", "sum"), completion=("completion", "sum"))
        index = pd.MultiIndex.from_product([self.late_games, self.ids], names=observed.index.names)
        self.blocks = observed.reindex(index, fill_value=0).to_numpy(float).reshape(len(self.late_games), len(self.ids), 3)
        if self.blocks[:, :, 0].sum(axis=0).min() <= 0:
            raise ValueError("Missing later denominator for a fixed-cohort CB")

    def evaluate(self, early_weights, late_weights):
        early_weights, late_weights = np.asarray(early_weights, float), np.asarray(late_weights, float)
        for weights, size in [(early_weights, len(self.early.game_ids)), (late_weights, len(self.late_games))]:
            if weights.shape != (size,) or not np.isfinite(weights).all() or not (weights > 0).all():
                raise ValueError("Expected aligned positive finite game weights")
        scores, negative = self.early.scores(early_weights)
        x = scores[1][self.take]
        counts = np.einsum("g,gck->ck", late_weights, self.blocks)
        rates = 100 * counts[:, 1:] / counts[:, :1]
        values = np.array([float(correlation(x, rates[:, j], method))
                           for j in range(2) for method in ["Pearson", "Spearman"]])
        return values, negative, x, rates


def calculate(early, later, table, repetitions=1000, seed=42, progress_every=100):
    if repetitions < 2:
        raise ValueError("Need at least two draws")
    engine = ValidationEngine(early, later, table.cb_id)
    n_early, n_late = len(engine.early.game_ids), len(engine.late_games)
    if min(n_early, n_late) < 2:
        raise ValueError("Need at least two observed games per period")
    point, original_negative, scores, outcome_rates = engine.evaluate(np.ones(n_early), np.ones(n_late))
    np.testing.assert_allclose(scores, table.early_adjusted_separation, rtol=1e-10, atol=1e-10)
    np.testing.assert_allclose(outcome_rates, table[["late_PD_per_100", "late_completion_pct"]], rtol=1e-12, atol=1e-12)
    if not np.isfinite(point).all():
        raise ValueError("Original fixed-cohort associations are undefined")
    rng = np.random.default_rng(seed)
    draws = np.full((repetitions, 4), np.nan)
    # Generate the two independent period weight sets once; all statistics share them.
    early_weights = rng.dirichlet(np.ones(n_early), size=repetitions) * n_early
    late_weights = rng.dirichlet(np.ones(n_late), size=repetitions) * n_late
    negative_draws, maximum_negative = 0, 0
    for i in range(repetitions):
        draws[i], negative, _, _ = engine.evaluate(early_weights[i], late_weights[i])
        negative_draws += int(negative > 0)
        maximum_negative = max(maximum_negative, negative)
        if progress_every and (i + 1) % progress_every == 0:
            print(f"Coverage validation: {i + 1:,}/{repetitions:,} game-weight draws", flush=True)
    records, names = [], []
    for j, (key, label, direction) in enumerate(COMPARISONS):
        for m, method in enumerate(["Pearson", "Spearman"]):
            index = 2 * j + m
            values = draws[:, index]
            valid = np.isfinite(values)
            lower, upper = np.quantile(values[valid], [.025, .975]) if valid.any() else (np.nan, np.nan)
            names.append(f"{key}_{method}")
            records.append({"comparison": label, "method": method, "CBs": len(table),
                "expected_direction": direction, "estimate": point[index],
                "credible_lower_95": lower, "credible_upper_95": upper,
                "valid_draws": int(valid.sum()), "undefined_draws": int((~valid).sum())})
    metadata = {"season": 2022, "fixed_CBs": len(table), "fixed_cb_ids": table.cb_id.astype(int).tolist(),
        "early_weeks": [1, 4], "late_weeks": [5, 9], "early_games": n_early, "late_games": n_late,
        "early_reference_assignments": len(early), "late_outcome_records": len(later),
        "late_PD_events": int(later.passDefensed.sum()), "late_completion_events": int(later.passResult.eq("C").sum()),
        "repetitions": repetitions, "seed": seed, "smoothing_weight": 10,
        "method": "Positive Dirichlet(1) game weights, independent periods, shared across CBs and both comparisons",
        "early_reference_refitted_per_draw": True, "cohort_reselected_in_draws": False,
        "original_scores_and_outcome_rates_reproduced": True,
        "late_outcomes_used_to_fit_early_reference": False,
        "negative_original_early_reference_predictions": original_negative,
        "draws_with_negative_early_references": negative_draws,
        "maximum_negative_early_references_in_one_draw": maximum_negative,
        "negative_reference_predictions_clipped": False,
        "assignment_model_final_test_evaluated": False,
        "limitations": ["Exploratory, conditional on observed support, recorded assignments, fixed cohort and model choices.",
                        "Neither PD credit nor completion percentage is a complete coverage grade.",
                        "Related later outcomes share a denominator; they are not independent validation studies.",
                        "Game weights do not resolve opponent/role confounding, source error or dependence across games.",
                        "No causal QB-fault allocation, final CB ranking or proof of the INT thesis."]}
    return pd.DataFrame(records), pd.DataFrame(draws, columns=names).rename_axis("draw").reset_index(), metadata


def main():
    output = PROJECT / "data/processed"
    staging = PROJECT / "data/staging/coverage_validation_2022"
    preparation_path = output / "cb_coverage_validation_2022_metadata.json"
    preparation = json.loads(preparation_path.read_text())
    for group in ["source_hashes", "output_hashes"]:
        for relative, expected in preparation[group].items():
            if sha256((PROJECT / relative).read_bytes()).hexdigest() != expected:
                raise ValueError(f"Changed validation dependency: {relative}")
    early_path = staging / "early_reference_rows.parquet"
    later_path = staging / "late_primary_non_int_outcomes.parquet"
    table_path = output / "cb_coverage_validation_2022.parquet"
    early, later, table = [pd.read_parquet(p) for p in [early_path, later_path, table_path]]
    if len(table) != 68 or table.cb_id.tolist() != preparation["fixed_cb_ids"]:
        raise ValueError("Original 68-CB membership changed")
    summary, draws, metadata = calculate(early, later, table)
    np.testing.assert_allclose(summary.estimate, [-.2306, -.2479, .1566, .1236], atol=.000051, rtol=0)
    summary_path = output / "cb_coverage_validation_uncertainty_2022.csv"
    draws_path = output / "cb_coverage_validation_draws_2022.parquet"
    summary.to_csv(summary_path, index=False)
    draws.to_parquet(draws_path, index=False)
    metadata["analyst_reported_point_estimates_reproduced"] = True
    metadata["source_hashes"] = {str(p.relative_to(PROJECT)): sha256(p.read_bytes()).hexdigest()
        for p in [preparation_path, early_path, later_path, table_path,
                  PROJECT / "scripts/coverage_validation_uncertainty_2022.py",
                  PROJECT / "scripts/coverage_route_uncertainty.py",
                  PROJECT / "scripts/coverage_context_uncertainty.py",
                  PROJECT / "scripts/coverage_context.py",
                  PROJECT / "scripts/coverage_period_uncertainty_2025.py",
                  PROJECT / "docs/coverage_validation_2022_specification.md"]}
    metadata["output_hashes"] = {str(p.relative_to(PROJECT)): sha256(p.read_bytes()).hexdigest()
                                 for p in [summary_path, draws_path]}
    (output / "cb_coverage_validation_uncertainty_2022_metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
    print(summary.to_string(index=False))
    print(json.dumps({k: metadata[k] for k in ["negative_original_early_reference_predictions",
          "draws_with_negative_early_references", "maximum_negative_early_references_in_one_draw"]}, indent=2))


if __name__ == "__main__":
    main()
