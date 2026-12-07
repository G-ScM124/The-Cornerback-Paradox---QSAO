"""Freeze early 2023 passer references and evaluate actual INTs in later games."""

from hashlib import sha256
import json

import numpy as np
import pandas as pd

from validate_assignment_rules import PROJECT


METHODS = {"Pooled": "p_pooled", "Past passer INT": "p_past_INT", "Past passer worthy": "p_past_worthy"}
KEYS = ["game_id", "play_id"]


def fit_reference(early, pooling_weight=100):
    if pooling_weight <= 0 or early.empty:
        raise ValueError("Need a positive fixed pooling weight and training observations")
    if early.duplicated(KEYS).any() or early["passer_player_id"].isna().any():
        raise ValueError("Duplicate attempts or missing training passer IDs")
    if early[["charted_interception_worthy", "actual_interception"]].isna().any(axis=None):
        raise ValueError("Unknown training charting/outcome: review scope before fitting")
    rows = early.assign(worthy_INT=early["charted_interception_worthy"] & early["actual_interception"])
    counts = rows.groupby("passer_player_id", as_index=False).agg(
        early_attempts=("play_id", "size"), early_worthy=("charted_interception_worthy", "sum"),
        early_INTs=("actual_interception", "sum"))
    n = len(rows)
    w, i, j = [int(rows[c].sum()) for c in ["charted_interception_worthy", "actual_interception", "worthy_INT"]]
    if not 0 < w < n or not 0 < i < n:
        raise ValueError("Early reference needs both worthy categories and both actual outcomes")
    reference = {"pooling_weight": pooling_weight, "early_attempts": n, "early_worthy": w,
                 "early_INTs": i, "early_worthy_INTs": j, "pooled_INT_rate": i / n,
                 "pooled_worthy_rate": w / n, "pooled_INT_given_worthy": j / w,
                 "pooled_INT_given_not_worthy": (i - j) / (n - w)}
    return counts, reference


def predict(later, counts, reference):
    # Explicit whitelist: later outcomes and later charting are not read here.
    columns = KEYS + ["week", "passer_player_id", "passer_player_name"]
    if later.duplicated(KEYS).any() or later["passer_player_id"].isna().any():
        raise ValueError("Duplicate attempts or missing evaluation passer IDs")
    result = later[columns].merge(counts, on="passer_player_id", how="left", validate="many_to_one")
    result["passer_seen_early"] = result["early_attempts"].notna()
    count_columns = ["early_attempts", "early_worthy", "early_INTs"]
    result[count_columns] = result[count_columns].fillna(0).astype("int64")
    k = reference["pooling_weight"]
    result["p_pooled"] = reference["pooled_INT_rate"]
    result["p_past_INT"] = (result["early_INTs"] + k * reference["pooled_INT_rate"]) / (result["early_attempts"] + k)
    worthy_probability = (result["early_worthy"] + k * reference["pooled_worthy_rate"]) / (result["early_attempts"] + k)
    result["p_past_worthy"] = (
        worthy_probability * reference["pooled_INT_given_worthy"]
        + (1 - worthy_probability) * reference["pooled_INT_given_not_worthy"])
    probabilities = result[list(METHODS.values())].to_numpy(float)
    if not (np.isfinite(probabilities) & (probabilities > 0) & (probabilities < 1)).all():
        raise ValueError("Unsupported predicted probabilities")
    return result


def score_predictions(predictions, later_outcomes, repetitions=1000, seed=42):
    evaluated = predictions.merge(later_outcomes[KEYS + ["actual_interception"]],
                                  on=KEYS, how="left", validate="one_to_one")
    if evaluated["actual_interception"].isna().any():
        raise ValueError("Unmatched or unknown evaluation outcome")
    y = evaluated["actual_interception"].to_numpy(float)
    loss_rows = pd.DataFrame({"game_id": evaluated["game_id"], "attempts": 1})
    for method, column in METHODS.items():
        p = evaluated[column].to_numpy(float)
        loss_rows[f"{method}_log_loss"] = -(y * np.log(p) + (1 - y) * np.log1p(-p))
        loss_rows[f"{method}_Brier_score"] = (y - p) ** 2
    game_losses = loss_rows.groupby("game_id", sort=True).sum()
    n_games = len(game_losses)
    weights = np.random.default_rng(seed).multinomial(
        n_games, np.ones(n_games) / n_games, size=repetitions)
    denominator = weights @ game_losses["attempts"].to_numpy(float)
    summary = []
    for method, column in METHODS.items():
        result = {"reference": method, "evaluation_attempts": len(evaluated), "evaluation_games": n_games,
                  "observed_INTs": int(y.sum()), "expected_INTs": float(evaluated[column].sum())}
        for metric in ["log_loss", "Brier_score"]:
            losses = game_losses[f"{method}_{metric}"].to_numpy(float)
            pooled_losses = game_losses[f"Pooled_{metric}"].to_numpy(float)
            delta_draws = weights @ (losses - pooled_losses) / denominator
            result[metric] = float(losses.sum() / len(evaluated))
            result[f"{metric}_change_from_pooled"] = float((losses - pooled_losses).sum() / len(evaluated))
            result[f"{metric}_change_lower_95"], result[f"{metric}_change_upper_95"] = np.quantile(
                delta_draws, [.025, .975])
            result[f"{metric}_valid_draws"] = int(np.isfinite(delta_draws).sum())
        summary.append(result)
    return evaluated, pd.DataFrame(summary), game_losses


def main():
    path = PROJECT / "data/processed/interception_opportunities_2023.parquet"
    rows = pd.read_parquet(path)
    early = rows.loc[rows["week"].between(1, 9)].copy()
    later = rows.loc[rows["week"].between(10, 18)].copy()
    if set(early["game_id"]) & set(later["game_id"]):
        raise ValueError("Training and evaluation games overlap")
    if len(early) + len(later) != len(rows):
        raise ValueError("Rows outside the fixed windows")
    counts, reference = fit_reference(early, pooling_weight=100)
    predictions = predict(later, counts, reference)
    evaluated, summary, game_losses = score_predictions(predictions, later)
    destination = PROJECT / "data/processed"
    counts.to_csv(destination / "passer_temporal_training_counts_2023.csv", index=False)
    evaluated.to_parquet(destination / "passer_temporal_predictions_2023.parquet", index=False)
    summary.to_csv(destination / "passer_temporal_validation_2023.csv", index=False)
    game_losses.to_parquet(destination / "passer_temporal_game_losses_2023.parquet")
    metadata = {"prepared_date": "2026-12-06", "training_weeks": [1, 9], "evaluation_weeks": [10, 18],
                "training_games": int(early["game_id"].nunique()), "evaluation_games": int(later["game_id"].nunique()),
                "training_attempts": len(early), "evaluation_attempts": len(later),
                "evaluation_passers": int(later["passer_player_id"].nunique()),
                "evaluation_attempts_with_unseen_passer": int((~predictions["passer_seen_early"]).sum()),
                "reference": reference, "bootstrap_repetitions": 1000, "seed": 42,
                "bootstrap": "Paired ordinary evaluation-game resampling, fixed fitted early rates",
                "later_charting_used_in_predictions": False, "training_refitted_in_bootstrap": False,
                "2022_assignment_final_test_scored": False,
                "source_hashes": {str(p.relative_to(PROJECT)): sha256(p.read_bytes()).hexdigest()
                                  for p in [path, PROJECT / "scripts/validate_passer_context.py",
                                            PROJECT / "docs/passer_temporal_validation_specification.md"]},
                "limitations": ["Retrospective temporal check after inspecting full-season descriptive tables.",
                                "Historical revised charting snapshot; not a verified as-of-game-date backtest.",
                                "Loss bands omit fitting and source-label uncertainty.",
                                "No causal attribution or individual CB target denominator established."]}
    (destination / "passer_temporal_validation_2023_metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
    print(summary.to_string(index=False))
    print(json.dumps({k: metadata[k] for k in ["training_attempts", "evaluation_attempts", "evaluation_passers",
                                             "evaluation_attempts_with_unseen_passer", "reference"]}, indent=2))


if __name__ == "__main__":
    main()
