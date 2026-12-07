"""Prepare the full defined 2023 pass universe and preserve FTN assessments.

No responsibility inference, CB ranking or statistical model is fitted here.
"""

from hashlib import sha256
import json

import pandas as pd

from validate_assignment_rules import PROJECT


def build_opportunities(context, tracking):
    keys = ["game_id", "play_id"]
    if context.duplicated(keys).any():
        raise ValueError("Duplicate PBP play identities")
    outcome_flags = context[["complete_pass", "incomplete_pass", "interception"]].eq(1)
    eligibility = (
        context["season"].eq(2023) & context["season_type"].eq("REG")
        & context["week"].between(1, 18) & context["pass_attempt"].eq(1)
        & context["sack"].eq(0) & context["qb_spike"].eq(0)
        & context["pbp_no_play_type"].eq(False)
    )
    if outcome_flags.loc[eligibility].sum(axis=1).gt(1).any():
        raise ValueError("Conflicting PBP outcomes")
    resolved = outcome_flags.sum(axis=1).eq(1)
    selected = context.loc[eligibility & resolved].copy()
    if selected["bdb_game_id"].isna().any():
        raise ValueError("Missing numeric game identity for the tracking availability check")
    selected["tracking_game_id"] = pd.to_numeric(selected["bdb_game_id"], errors="raise").astype("int64")
    selected["pass_result"] = selected[["complete_pass", "incomplete_pass", "interception"]].eq(1).idxmax(axis=1).map(
        {"complete_pass": "C", "incomplete_pass": "I", "interception": "IN"})
    selected["actual_interception"] = selected["interception"].eq(1)
    fields = {"ftn_is_interception_worthy": "charted_interception_worthy",
              "ftn_is_catchable_ball": "charted_catchable_ball", "ftn_is_drop": "charted_receiver_drop",
              "ftn_is_throw_away": "charted_throwaway", "ftn_is_contested_ball": "charted_contested_ball"}
    for original, name in fields.items():
        known = selected[original].dropna()
        if not known.map(lambda v: isinstance(v, bool)).all():
            raise ValueError(f"Unexpected nonboolean charting values in {original}")
        selected[name] = selected[original].astype("boolean")
        if (selected[name].notna() & ~selected["charting_join"].eq("both")).any():
            raise ValueError("Charting value without a matching charting record")
    available = tracking.loc[tracking["credit_scope_eligible"], ["game_id", "play_id"]].rename(
        columns={"game_id": "tracking_game_id"})
    if available.duplicated(["tracking_game_id", "play_id"]).any():
        raise ValueError("Duplicate tracking play identities")
    available["tracking_available"] = True
    selected = selected.merge(available, on=["tracking_game_id", "play_id"], how="left", validate="one_to_one")
    selected["tracking_available"] = selected["tracking_available"].eq(True)
    columns = keys + ["tracking_game_id", "season", "week", "posteam", "defteam", "qtr", "down", "ydstogo",
                      "passer_player_id", "passer_player_name", "receiver_player_id", "receiver_player_name",
                      "interception_player_id", "interception_player_name", "air_yards", "pass_result",
                      "actual_interception", "charting_join", "tracking_available"] + list(fields.values())
    return selected[columns].sort_values(keys, kind="stable").reset_index(drop=True)


def main():
    pointer_path = PROJECT / "data/staging/context/latest_2023.json"
    pointer = json.loads(pointer_path.read_text())
    context_path = PROJECT / pointer["staging_directory"] / "play_context_2023.parquet"
    tracking_path = PROJECT / "data/staging/bdb2026_context/play_context_tracking_2023.parquet"
    opportunities = build_opportunities(pd.read_parquet(context_path), pd.read_parquet(tracking_path))
    destination = PROJECT / "data/processed"
    opportunities.to_parquet(destination / "interception_opportunities_2023.parquet", index=False)
    audit = opportunities.groupby("pass_result").agg(
        attempts=("play_id", "size"), charted_known=("charted_interception_worthy", "count"),
        tracking_available=("tracking_available", "sum"))
    audit["charted_unknown"] = audit["attempts"] - audit["charted_known"]
    audit.to_csv(destination / "interception_opportunities_2023_availability.csv")
    metadata = {"prepared_date": "2026-12-06", "season": 2023, "weeks": [1, 18],
                "attempts": len(opportunities), "games": int(opportunities["game_id"].nunique()),
                "actual_interceptions_any_defender": int(opportunities["actual_interception"].sum()),
                "known_worthy_charting": int(opportunities["charted_interception_worthy"].notna().sum()),
                "tracking_available": int(opportunities["tracking_available"].sum()),
                "unit": "One eligible pass attempt, not one CB assignment or CB target",
                "attribution": "FTN Data via nflverse; actual play outcomes from nflverse PBP",
                "source_dictionary": "https://nflreadr.nflverse.com/articles/dictionary_ftn_charting.html",
                "source_manifest": pointer["source_manifest"],
                "missing_charting_filled": False, "CB_responsibility_inferred": False,
                "assignment_final_test_evaluated": False,
                "source_hashes": {str(p.relative_to(PROJECT)): sha256(p.read_bytes()).hexdigest()
                                  for p in [context_path, tracking_path,
                                            PROJECT / "scripts/prepare_interception_opportunities.py"]},
                "limitations": ["Retrospective charting is not causal QB-fault identification.",
                                "Actual INT includes all defensive positions.",
                                "This supplement does not resolve assigned-CB targets or complete the thesis."]}
    (destination / "interception_opportunities_2023_metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
    print(audit.to_string())
    print(json.dumps({k: metadata[k] for k in ["attempts", "games", "actual_interceptions_any_defender", "known_worthy_charting", "tracking_available"]}, indent=2))


if __name__ == "__main__":
    main()
