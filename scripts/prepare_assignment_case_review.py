"""Prepare the complete validation Man/10+ case review, without changing labels.

This diagnostic does not fit a model, inspect reserved weeks, or determine whose
football responsibility was correct. Source label disagreement is not film proof.
"""

from hashlib import sha256
import json

import pandas as pd

from validate_assignment_rules import PROJECT, KEYS


def main():
    destination = PROJECT / "data/staging/assignment_movement_2022"
    source = destination / "movement_dev_validation_predictions.parquet"
    predictions = pd.read_parquet(source)
    rows = predictions.loc[
        predictions["phase"].eq("validation")
        & predictions["pff_manZone"].eq("Man")
        & predictions["recorded_separation_band"].eq("10+")
    ].copy()
    names_path = PROJECT / "data/raw/bdb2025/players.csv"
    names = pd.read_csv(names_path, usecols=["nflId", "displayName"])
    if names["nflId"].duplicated().any():
        raise ValueError("Source-era player reference IDs must be unique")
    lookup = names.set_index("nflId")["displayName"]
    for identity, name in [
        ("cb_id", "cb_name"), ("assigned_receiver_id", "recorded_receiver_name"),
        ("proposed_receiver_id", "proposed_receiver_name"),
        ("pff_secondaryDefensiveCoverageMatchupNflId", "secondary_receiver_name"),
    ]:
        rows[name] = rows[identity].map(lookup)
        if rows.loc[rows[identity].notna(), name].isna().any():
            raise ValueError(f"Unmapped player in {identity}")
    rows["proposed_matches_recorded_secondary"] = (
        rows["pff_secondaryDefensiveCoverageMatchupNflId"].notna()
        & rows["proposed_receiver_id"].eq(rows["pff_secondaryDefensiveCoverageMatchupNflId"]))
    rows["absolute_separation_error"] = rows["separation_error"].abs()
    columns = KEYS + [
        "cb_name", "assigned_receiver_id", "recorded_receiver_name", "proposed_receiver_id",
        "proposed_receiver_name", "pff_secondaryDefensiveCoverageMatchupNflId", "secondary_receiver_name",
        "primary_agrees", "proposed_matches_recorded_secondary", "top_probability",
        "recorded_distance_at_input_end", "proposed_distance_at_input_end", "separation_error",
        "absolute_separation_error",
    ]
    review = rows[columns].sort_values(KEYS, kind="stable").reset_index(drop=True)
    if review.duplicated(KEYS).any():
        raise ValueError("Duplicate case identity")
    disagreements = review.loc[~review["primary_agrees"]].sort_values(
        "absolute_separation_error", ascending=False, kind="stable")
    review.to_csv(destination / "validation_man_wide_case_review.csv", index=False)
    disagreements.to_csv(destination / "validation_man_wide_primary_disagreements.csv", index=False)
    metadata = {
        "scope": "All retained validation (weeks 5–6) Man cases with recorded distance >=10 yards",
        "cases": len(review), "primary_disagreements": len(disagreements),
        "disagreements_matching_recorded_secondary": int(
            disagreements["proposed_matches_recorded_secondary"].sum()),
        "unique_plays_in_disagreements": len(disagreements[["gameId", "playId"]].drop_duplicates()),
        "labels_changed": False, "model_refitted": False, "final_test_evaluated": False,
        "source_hashes": {str(p.relative_to(PROJECT)): sha256(p.read_bytes()).hexdigest()
                          for p in [source, names_path]},
        "interpretation": "Primary disagreement is a review flag, not proof of charting error or CB fault.",
    }
    (destination / "validation_man_wide_review_metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
    print(json.dumps(metadata, indent=2))
    print(disagreements[["cb_name", "recorded_receiver_name", "proposed_receiver_name",
                         "proposed_matches_recorded_secondary", "top_probability", "separation_error"]].to_string(index=False))


if __name__ == "__main__":
    main()
