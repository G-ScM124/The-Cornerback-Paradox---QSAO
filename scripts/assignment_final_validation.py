"""Final quantitative check of the frozen movement assignment candidate.

No film work. Reference labels are provider-recorded primary/secondary matchups.
Freeze the existing development fit BEFORE opening weeks 7–9 reference labels.
Evaluate once; future executions verify and reuse the final results. Neither
features, coefficients, thresholds nor cohorts may be selected using this test.
This assesses label reproduction and distance preservation, not latent CB skill.
"""

import argparse
from hashlib import sha256
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from assignment_movement_model import (preprocess, group_layout, softmax,
                                        proposals_from_scores, nearest_proposals)
from validate_assignment_rules import PROJECT, KEYS

OUTPUT = PROJECT/"data/processed/assignment_final_validation_2022"
METHODS = {"Movement choice": "movement_accepts", "Nearest receiver": "nearest_accepts",
           "Nearest with distance/margin screen": "screened_accepts"}
SEED, DRAWS = 42, 1000
BANDS = ["0–<2", "2–<5", "5–<10", "10+"]
METRICS = ["retention", "primary_agreement_if_accepted", "primary_agreement_all_cases",
           "primary_or_secondary_agreement_if_accepted", "target_precision", "target_recall_all",
           "distance_bias", "distance_MAE", "distance_RMSE"]


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def protocol():
    """This does not load final labels or calculate final correctness."""
    model_path = PROJECT/"data/staging/assignment_movement_2022/movement_model.json"
    model = json.loads(model_path.read_text())
    if model["training_weeks"] != [1, 4] or model["validation_weeks"] != [5, 6]:
        raise ValueError("Expected unchanged development/validation split")
    for relative, expected in model["source_hashes"].items():
        if digest(PROJECT/relative) != expected:
            raise ValueError(f"Frozen model dependency changed: {relative}")
    settings = {"reference_season": 2022, "training_weeks": [1, 4], "validation_weeks": [5, 6],
        "final_weeks": [7, 9], "model_sha256": digest(model_path), "model_refitted": False,
        "thresholds_changed": False, "methods": METHODS, "distance_bands": BANDS,
        "draws": DRAWS, "seed": SEED,
        "model_selection_after_final_test": False,
        "method": "Shared positive Dirichlet game weights, conditional on fixed fitted model and recorded labels",
        "purpose": "Close the frozen assignment method assessment using recorded labels; no automatic 2023 transfer claim",
        "film_review_required": False}
    OUTPUT.mkdir(parents=True, exist_ok=True)
    path = OUTPUT/"frozen_protocol.json"
    if path.exists() and json.loads(path.read_text()) != settings:
        raise ValueError("Final protocol differs from its frozen copy; do not reuse the final set for a new candidate")
    if not path.exists():
        path.write_text(json.dumps(settings, indent=2)+"\n")
    return model, settings


def frozen_predictions(features, model):
    if features.empty or not features.week.between(7, 9).all() or not features.phase.eq("reserved_final").all():
        raise ValueError("Final prediction input must contain weeks 7–9 only")
    rows = features.sort_values(KEYS+["receiver_id"], kind="stable").reset_index(drop=True)
    if rows.duplicated(KEYS+["receiver_id"]).any():
        raise ValueError("Duplicate final candidate")
    before = json.dumps(model["preprocessing"], sort_keys=True)
    design, _, supported = preprocess(rows, model["preprocessing"])
    if json.dumps(model["preprocessing"], sort_keys=True) != before:
        raise ValueError("Final features altered frozen preprocessing")
    beta = np.asarray(model["coefficients"], float)
    if design.shape[1] != len(beta):
        raise ValueError("Frozen coefficient dimension mismatch")
    starts, sizes = group_layout(rows)
    scores = design@beta
    probabilities, _ = softmax(scores, starts, sizes)
    movement = proposals_from_scores(rows, scores, probabilities, supported)
    nearest = nearest_proposals(rows)
    return rows, movement, nearest, probabilities


def join_reference(proposals, candidates, references):
    if not proposals.week.between(7, 9).all() or not references.week.between(7, 9).all():
        raise ValueError("Final scoring cannot mix development/validation observations")
    fields = KEYS+["assigned_receiver_id", "intended_target_id", "assignment_targeted",
                   "pff_secondaryDefensiveCoverageMatchupNflId"]
    result = proposals.merge(references[fields], on=KEYS, how="left", validate="one_to_one")
    if result.assigned_receiver_id.isna().any():
        raise ValueError("Missing provider primary reference")
    matches = candidates[KEYS+["receiver_id", "candidate_distance"]].merge(
        references[KEYS+["assigned_receiver_id"]], on=KEYS, validate="many_to_one")
    matches = matches.loc[matches.receiver_id.eq(matches.assigned_receiver_id), KEYS+["candidate_distance"]].rename(
        columns={"candidate_distance": "recorded_distance_at_input_end"})
    result = result.merge(matches, on=KEYS, how="left", validate="one_to_one")
    if result.recorded_distance_at_input_end.isna().any():
        raise ValueError("Recorded primary absent from a retained final candidate pool")
    result["primary_agrees"] = result.proposed_receiver_id.eq(result.assigned_receiver_id)
    secondary = result.pff_secondaryDefensiveCoverageMatchupNflId
    result["primary_or_secondary_agrees"] = result.primary_agrees | (secondary.notna() & result.proposed_receiver_id.eq(secondary))
    result["target_known"] = result.assignment_targeted.notna()
    result["recorded_targeted"] = result.assignment_targeted.eq(True).fillna(False) | (secondary.notna() & secondary.eq(result.intended_target_id))
    result["proposed_targeted"] = result.proposed_receiver_id.eq(result.intended_target_id)
    result["distance_error"] = result.proposed_distance_at_input_end-result.recorded_distance_at_input_end
    result["recorded_distance_band"] = pd.cut(result.recorded_distance_at_input_end,
        [-np.inf, 2, 5, 10, np.inf], labels=BANDS, right=False)
    return result


def game_blocks(rows, accepted_column, games):
    a = rows[accepted_column].to_numpy(bool)
    known, positive = rows.target_known.to_numpy(bool), rows.recorded_targeted.to_numpy(bool)
    predicted = rows.proposed_targeted.to_numpy(bool)
    error = rows.distance_error.to_numpy(float)
    counts = pd.DataFrame({"gameId": rows.gameId, "cases": 1, "accepted": a.astype(float),
        "primary": (a & rows.primary_agrees.to_numpy(bool)).astype(float),
        "both": (a & rows.primary_or_secondary_agrees.to_numpy(bool)).astype(float),
        "target_positive": (known & positive).astype(float),
        "target_predicted": (a & known & predicted).astype(float),
        "target_correct": (a & known & positive & predicted).astype(float),
        "error": np.where(a, error, 0), "absolute_error": np.where(a, np.abs(error), 0),
        "squared_error": np.where(a, error**2, 0)})
    return counts.groupby("gameId").sum().reindex(games, fill_value=0).to_numpy(float)


def ratios(totals):
    def d(a, b):
        return np.divide(totals[..., a], totals[..., b], out=np.full(totals.shape[:-1], np.nan), where=totals[..., b] > 0)
    return np.stack([d(1, 0), d(2, 1), d(2, 0), d(3, 1), d(6, 5), d(6, 4), d(7, 1), d(8, 1), np.sqrt(d(9, 1))], axis=-1)


def summarize(tables, games, repetitions=DRAWS, seed=SEED):
    definitions, blocks = [], []
    for method, (table, column) in tables.items():
        for scheme in ["All", "Man", "Zone", "Other"]:
            part = table if scheme == "All" else table.loc[table.pff_manZone.eq(scheme)]
            for band in ["All"]+BANDS:
                group = part if band == "All" else part.loc[part.recorded_distance_band.eq(band)]
                if group.empty:
                    continue
                definitions.append({"method": method, "scheme": scheme, "recorded_distance_band": band,
                                    "cases": len(group), "accepted_cases": int(group[column].sum())})
                blocks.append(game_blocks(group, column, games))
    blocks = np.asarray(blocks)
    point = ratios(blocks.sum(axis=1))
    rng = np.random.default_rng(seed)
    weights = rng.dirichlet(np.ones(len(games)), size=repetitions)*len(games)
    sampled = ratios(np.einsum("dg,kgm->dkm", weights, blocks))
    records = []
    for j, definition in enumerate(definitions):
        for k, name in enumerate(METRICS):
            values = sampled[:, j, k]
            valid = np.isfinite(values)
            lower, upper = np.quantile(values[valid], [.025, .975]) if valid.any() else [np.nan, np.nan]
            records.append(definition | {"metric": name, "estimate": point[j, k],
                "conditional_lower_95": lower, "conditional_upper_95": upper,
                "valid_draws": int(valid.sum()), "undefined_draws": int((~valid).sum())})
    paired = []
    for scheme in ["All", "Man", "Zone", "Other"]:
        for band in ["All"]+BANDS:
            indices = {d["method"]: i for i, d in enumerate(definitions) if d["scheme"] == scheme and d["recorded_distance_band"] == band}
            if not {"Movement choice", "Nearest receiver"} <= set(indices):
                continue
            a, b = indices["Movement choice"], indices["Nearest receiver"]
            # Same denominator for both methods, including abstentions.
            k = METRICS.index("primary_agreement_all_cases")
            delta = sampled[:, a, k]-sampled[:, b, k]
            valid = np.isfinite(delta)
            lo, hi = np.quantile(delta[valid], [.025, .975]) if valid.any() else [np.nan, np.nan]
            paired.append({"scheme": scheme, "recorded_distance_band": band,
                "metric": "movement_minus_nearest_primary_agreement_all_cases", "estimate": point[a, k]-point[b, k],
                "conditional_lower_95": lo, "conditional_upper_95": hi, "valid_draws": int(valid.sum())})
    return pd.DataFrame(records), pd.DataFrame(paired), sampled, definitions


def write_notebook():
    cells = []
    def add(text, kind="code"):
        c = {"cell_type": kind, "id": f"final-assignment-{len(cells):03d}", "metadata": {}, "source": text.splitlines(keepends=True)}
        if kind == "code":
            c.update(execution_count=None, outputs=[])
        cells.append(c)
    add("# Quantitative assignment validation\n\nThe existing candidate is frozen and evaluated on weeks 7–9 using provider-recorded assignments. Film review is outside this study. Agreement with recorded labels is not verified football responsibility.\n", "markdown")
    add('''from pathlib import Path
import json
import pandas as pd
from IPython.display import display, Image
PROJECT = Path.cwd() if (Path.cwd()/"pyproject.toml").exists() else Path.cwd().parent
OUT = PROJECT/"data/processed/assignment_final_validation_2022"
metadata = json.loads((OUT/"metadata.json").read_text())
display(pd.Series(metadata["scope"]).to_frame("scope"))
''')
    for file in ["final_assignment_metrics.csv", "paired_method_comparison.csv", "probability_scores.csv", "probability_calibration.csv"]:
        add(f'print("{file}")\ndisplay(pd.read_csv(OUT/"{file}"))\n')
    add('display(Image(filename=str(PROJECT/"reports/figures/assignment_final_validation_2022/distance_errors.png")))\n')
    notebook = {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python", "version": "3.12"}}, "nbformat": 4, "nbformat_minor": 5}
    (PROJECT/"notebooks/14_quantitative_assignment_validation.ipynb").write_text(json.dumps(notebook, indent=1)+"\n")


def run():
    model, settings = protocol()  # Must precede any held-out label read.
    metadata_path = OUTPUT/"metadata.json"
    if metadata_path.exists():
        metadata = json.loads(metadata_path.read_text())
        for group in ["source_hashes", "output_hashes"]:
            for relative, expected in metadata[group].items():
                if digest(PROJECT/relative) != expected:
                    raise ValueError(f"Final assessment changed: {relative}; final set must not be reused for tuning")
        write_notebook()
        return metadata
    source = PROJECT/"data/staging/assignment_movement_2022"
    features_path = source/"candidate_features.parquet"
    reference_path = PROJECT/"data/processed/cb_primary_route_release_2022.parquet"
    features = pd.read_parquet(features_path, filters=[("phase", "==", "reserved_final")])
    rows, movement, nearest, probabilities = frozen_predictions(features, model)
    reference = pd.read_parquet(reference_path, filters=[("week", ">=", 7), ("week", "<=", 9), ("candidate_usable", "==", True)],
        columns=KEYS+["week", "assigned_receiver_id", "intended_target_id", "assignment_targeted", "pff_secondaryDefensiveCoverageMatchupNflId"])
    evaluated = {"Movement choice": (join_reference(movement, rows, reference), "movement_accepts")}
    near = join_reference(nearest, rows, reference)
    evaluated["Nearest receiver"] = near, "nearest_accepts"
    evaluated["Nearest with distance/margin screen"] = near, "screened_accepts"
    game_path = PROJECT/"data/raw/bdb2025/games.csv"
    game_table = pd.read_csv(game_path, usecols=["gameId", "week"])
    games = pd.Index(sorted(game_table.loc[game_table.week.between(7, 9), "gameId"]))
    summary, paired, draws, definitions = summarize(evaluated, games)
    starts, sizes = group_layout(rows)
    truth_rows = rows[KEYS+["receiver_id"]].merge(reference[KEYS+["assigned_receiver_id"]], on=KEYS, validate="many_to_one")
    truth = truth_rows.receiver_id.eq(truth_rows.assigned_receiver_id).to_numpy()
    if not (np.add.reduceat(truth.astype(int), starts) == 1).all():
        raise ValueError("Invalid final source label choice set")
    loss = np.add.reduceat(np.where(truth, -np.log(np.maximum(probabilities, 1e-15)), 0), starts)
    brier = np.add.reduceat((probabilities-truth)**2, starts)
    case = evaluated["Movement choice"][0]
    pd.DataFrame([{"case_count": len(case), "conditional_multiclass_log_loss": float(loss.mean()),
                   "multiclass_Brier": float(brier.mean())}]).to_csv(OUTPUT/"probability_scores.csv", index=False)
    calibration = []
    bins = pd.cut(case.top_probability, [0, .5, .7, .85, .95, 1.000001], include_lowest=True)
    for band in bins.cat.categories:
        part = case.loc[bins.eq(band)]
        calibration.append({"probability_band": str(band), "cases": len(part),
            "mean_probability": part.top_probability.mean(), "recorded_primary_agreement": part.primary_agrees.mean(),
            "accepted_cases": int(part.movement_accepts.sum())})
    pd.DataFrame(calibration).to_csv(OUTPUT/"probability_calibration.csv", index=False)
    summary.to_csv(OUTPUT/"final_assignment_metrics.csv", index=False)
    paired.to_csv(OUTPUT/"paired_method_comparison.csv", index=False)
    case.to_parquet(OUTPUT/"final_movement_comparisons.parquet", index=False)
    near.to_parquet(OUTPUT/"final_nearest_comparisons.parquet", index=False)
    np.savez_compressed(OUTPUT/"conditional_metric_draws.npz", draws=draws, metrics=np.array(METRICS))
    (OUTPUT/"draw_definition_order.json").write_text(json.dumps(definitions, indent=2)+"\n")
    figdir = PROJECT/"reports/figures/assignment_final_validation_2022"
    figdir.mkdir(parents=True, exist_ok=True)
    chosen = summary.loc[summary.scheme.eq("All") & summary.recorded_distance_band.ne("All") & summary.metric.eq("distance_MAE")]
    fig, ax = plt.subplots(figsize=(8, 4.5), layout="constrained")
    for name in METHODS:
        part = chosen.loc[chosen.method.eq(name)].set_index("recorded_distance_band").reindex(BANDS)
        ax.plot(BANDS, part.estimate, marker="o", label=name)
    ax.set(xlabel="Recorded-primary distance band (yards)", ylabel="Mean absolute distance error (yards)",
           title="Frozen methods on held-out 2022 weeks 7–9")
    ax.legend(fontsize=8)
    for suffix in ["png", "svg"]:
        fig.savefig(figdir/f"distance_errors.{suffix}", dpi=180)
    plt.close(fig)
    metadata = {"scope": {"reference_candidates": len(reference), "retained_final_cases": len(case), "final_games": len(games),
        "unretained_reference_cases": len(reference)-len(case), "film_review_required": False,
        "model_refitted": False, "assignment_final_test_scored": True},
        "protocol": settings, "new_2023_CB_assignments_created": False,
        "source_hashes": {str(p.relative_to(PROJECT)): digest(p) for p in [features_path, reference_path, game_path,
            source/"movement_model.json", PROJECT/"scripts/assignment_final_validation.py", OUTPUT/"frozen_protocol.json"]},
        "output_hashes": {str(p.relative_to(PROJECT)): digest(p) for p in sorted(OUTPUT.iterdir()) if p.is_file() and p.name != "metadata.json"},
        "limitations": ["Provider assignment agreement is the validation target; source error and shared/dynamic responsibility remain possible.",
            "Final games were used in earlier coverage research; this is reserved assignment-model assessment, not a fully blinded new-season study.",
            "Conditional game bands do not refit the frozen model or estimate source-annotation uncertainty.",
            "Distance errors compare model and recorded primary at the same final pre-throw endpoint.",
            "No final-set-driven tuning, player removal, confidence cutoff or inferred 2023 CB ranking follows this test.",
            "Source-label replication, 2023 timing equivalence and transfer suitability remain separate questions."]}
    metadata_path.write_text(json.dumps(metadata, indent=2)+"\n")
    write_notebook()
    return metadata


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
