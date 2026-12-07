"""Join downloaded 2023 tracking to archived PBP/charting and player identities.

Preserves source disagreements and unknown credit. Does NOT infer responsible
receiver-CB matchups or create CB target denominators. Requires the separate
data/staging/context/latest_2023.json pointer produced by collect_context_data.py.
"""

from pathlib import Path
import json

import pandas as pd


PROJECT = Path(__file__).resolve().parents[1]
KEYS = ["game_id", "play_id"]


def main():
    audit = PROJECT / "data/staging/bdb2026_audit"
    destination = PROJECT / "data/staging/bdb2026_context"
    destination.mkdir(parents=True, exist_ok=True)
    pointer_path = PROJECT / "data/staging/context/latest_2023.json"
    pointer = json.loads(pointer_path.read_text())
    context_dir = PROJECT / pointer["staging_directory"]
    context = pd.read_parquet(context_dir / "play_context_2023.parquet").rename(
        columns={"game_id": "nflverse_game_id", "bdb_game_id": "game_id"})
    context["game_id"] = pd.to_numeric(context["game_id"], errors="raise").astype("int64")
    if context.duplicated(KEYS).any():
        raise ValueError("PBP context keys must be unique")
    players = pd.read_parquet(audit / "player_tracking_audit.parquet")
    bridge = pd.read_parquet(context_dir / "player_id_crosswalk.parquet")
    if bridge["nfl_id"].duplicated().any():
        raise ValueError("Conflicting numeric player-ID crosswalk")
    bridge_gsis = bridge.loc[bridge["gsis_id"].notna(), ["nfl_id", "gsis_id"]]
    if bridge_gsis["gsis_id"].duplicated().any():
        raise ValueError("Conflicting GSIS-to-NFL crosswalk")
    tracking = pd.read_csv(PROJECT / "data/raw/bdb2026/supplementary_data.csv", low_memory=False)
    tracking = tracking.loc[tracking["season"].eq(2023)].copy()
    if tracking.duplicated(KEYS).any():
        raise ValueError("Tracking supplementary keys must be unique")
    for role, prefix in [("Targeted Receiver", "tracking_target"), ("Passer", "tracking_passer")]:
        identities = players.loc[players["player_role"].eq(role), KEYS + ["nfl_id", "player_name"]]
        if identities.duplicated(KEYS).any():
            raise ValueError(f"Multiple players labeled {role}; review rather than selecting one")
        identities = identities.merge(bridge[["nfl_id", "gsis_id"]], on="nfl_id",
                                      how="left", validate="many_to_one").rename(columns={
            "nfl_id": f"{prefix}_nfl_id", "player_name": f"{prefix}_name",
            "gsis_id": f"{prefix}_gsis_id",
        })
        tracking = tracking.merge(identities, on=KEYS, how="left", validate="one_to_one")
    joined = tracking.merge(context, on=KEYS, how="left", validate="one_to_one",
                            suffixes=("_tracking", "_pbp"), indicator="pbp_join")
    if len(joined) != len(tracking):
        raise ValueError("PBP join changed tracking play count")
    joined["pbp_outcome"] = pd.Series(pd.NA, index=joined.index, dtype="string")
    for flag, outcome in [("complete_pass", "C"), ("incomplete_pass", "I"), ("interception", "IN")]:
        joined.loc[joined[flag].eq(1), "pbp_outcome"] = outcome
    joined["outcome_agrees"] = joined["pass_result"].eq(joined["pbp_outcome"]).astype("boolean").where(
        joined["pbp_outcome"].notna())
    for prefix, public_id in [("tracking_target", "receiver_player_id"),
                               ("tracking_passer", "passer_player_id")]:
        known = joined[f"{prefix}_gsis_id"].notna() & joined[public_id].notna()
        joined[f"{prefix}_identity_agrees"] = joined[f"{prefix}_gsis_id"].eq(
            joined[public_id]).astype("boolean").where(known)
    joined = joined.merge(bridge_gsis.rename(columns={
        "gsis_id": "interception_player_id", "nfl_id": "pbp_interceptor_nfl_id"}),
        on="interception_player_id", how="left", validate="many_to_one")
    interceptor_input = players[KEYS + ["nfl_id", "player_position", "player_role", "is_CB"]].rename(
        columns={"nfl_id": "pbp_interceptor_nfl_id", "player_position": "interceptor_input_position",
                 "player_role": "interceptor_input_role", "is_CB": "interceptor_is_tracked_defensive_CB"})
    joined = joined.merge(interceptor_input, on=KEYS + ["pbp_interceptor_nfl_id"],
                          how="left", validate="many_to_one", indicator="interceptor_input_join")
    joined["credit_scope_eligible"] = (
        joined["pbp_join"].eq("both") & joined["outcome_agrees"].fillna(False)
        & joined["play_nullified_by_penalty"].eq("N") & joined["pbp_no_play_type"].eq(False)
        & joined["interception"].isin([0, 1])
    )
    # The tracking Passer role can identify the snap recipient/original QB on
    # trick plays. Use the PBP credited thrower for identity context, retaining
    # the original tracking identity and explicit disagreement flag.
    joined["analysis_passer_gsis_id"] = joined["passer_player_id"].where(joined["credit_scope_eligible"])
    joined["analysis_passer_source"] = pd.Series(pd.NA, index=joined.index, dtype="string")
    joined.loc[joined["analysis_passer_gsis_id"].notna(), "analysis_passer_source"] = "nflverse_PBP_credited_passer"
    joined["interception_credit_status"] = "not_a_tracking_INT"
    tracking_int = joined["pass_result"].eq("IN")
    joined.loc[tracking_int, "interception_credit_status"] = "requires_outcome_or_scope_review"
    joined.loc[tracking_int & joined["play_nullified_by_penalty"].eq("Y"),
               "interception_credit_status"] = "nullified"
    trusted_int = tracking_int & joined["credit_scope_eligible"] & joined["interception"].eq(1)
    joined.loc[trusted_int & joined["interception_player_id"].isna(),
               "interception_credit_status"] = "interceptor_identity_missing"
    known_int = trusted_int & joined["interception_player_id"].notna()
    joined.loc[known_int, "interception_credit_status"] = "interceptor_not_in_input"
    joined.loc[known_int & joined["interceptor_input_join"].eq("both"),
               "interception_credit_status"] = "other_tracked_player"
    joined.loc[known_int & joined["interceptor_is_tracked_defensive_CB"].eq(True),
               "interception_credit_status"] = "tracked_defensive_CB"
    joined.to_parquet(destination / "play_context_tracking_2023.parquet", index=False)

    cb = players.loc[players["is_CB"], KEYS + ["nfl_id", "player_name"]].merge(
        bridge[["nfl_id", "gsis_id"]], on="nfl_id", how="left", validate="many_to_one"
    ).rename(columns={"nfl_id": "cb_id", "player_name": "cb_name", "gsis_id": "cb_gsis_id"})
    cb = cb.merge(joined[KEYS + ["season_tracking", "week_tracking", "pass_result",
                                "interception", "interception_player_id", "credit_scope_eligible",
                                "tracking_target_gsis_id", "tracking_passer_gsis_id",
                                "analysis_passer_gsis_id"]],
                  on=KEYS, how="left", validate="many_to_one")
    cb["actual_CB_INT_credit"] = pd.Series(pd.NA, index=cb.index, dtype="boolean")
    zero = cb["credit_scope_eligible"] & cb["interception"].eq(0)
    identified_int = (cb["credit_scope_eligible"] & cb["interception"].eq(1)
                      & cb["interception_player_id"].notna() & cb["cb_gsis_id"].notna())
    cb.loc[zero, "actual_CB_INT_credit"] = False
    cb.loc[identified_int, "actual_CB_INT_credit"] = cb.loc[identified_int, "cb_gsis_id"].eq(
        cb.loc[identified_int, "interception_player_id"])
    if cb.duplicated(KEYS + ["cb_id"]).any():
        raise ValueError("CB credit join multiplied player-play identities")
    if cb.groupby(KEYS)["actual_CB_INT_credit"].sum(min_count=1).gt(1).any():
        raise ValueError("More than one actual interceptor credited on a play")
    cb.to_parquet(destination / "CB_credit_observations_2023.parquet", index=False)

    public_outcome = pd.Series(pd.NA, index=context.index, dtype="string")
    for flag, outcome in [("complete_pass", "C"), ("incomplete_pass", "I"), ("interception", "IN")]:
        public_outcome.loc[context[flag].eq(1)] = outcome
    universe_mask = (context["pass_attempt"].eq(1) & context["sack"].eq(0)
                     & context["qb_spike"].eq(0) & context["pbp_no_play_type"].eq(False)
                     & public_outcome.notna())
    universe = context.loc[universe_mask, KEYS].copy()
    universe["pbp_outcome"] = public_outcome.loc[universe_mask]
    universe = universe.merge(tracking[KEYS], on=KEYS, how="left", validate="one_to_one",
                              indicator="tracking_join")
    universe["tracking_available"] = universe["tracking_join"].eq("both")
    coverage = universe.groupby("pbp_outcome").agg(
        defined_PBP_attempts=("play_id", "size"), tracked=("tracking_available", "sum"))
    coverage["tracking_share"] = coverage["tracked"] / coverage["defined_PBP_attempts"]
    coverage.to_csv(destination / "tracking_PBP_pass_coverage.csv")
    disagreements = joined.loc[
        joined["outcome_agrees"].eq(False)
        | joined["tracking_target_identity_agrees"].eq(False)
        | joined["tracking_passer_identity_agrees"].eq(False)
        | joined["tracking_passer_gsis_id"].isna()
        | joined["pbp_outcome"].isna(),
        KEYS + ["pass_result", "pbp_outcome", "play_description", "desc",
                "tracking_target_gsis_id", "receiver_player_id",
                "tracking_passer_gsis_id", "passer_player_id",
                "tracking_passer_name", "passer_player_name"],
    ]
    disagreements.to_csv(destination / "source_identity_outcome_review.csv", index=False)
    credit_counts = joined.loc[tracking_int, "interception_credit_status"].value_counts()
    credit_counts.rename_axis("status").to_csv(destination / "interception_credit_audit.csv")
    metadata = {
        "prepared_date": "2026-12-06", "tracking_plays": len(joined),
        "tracking_games": int(joined["game_id"].nunique()),
        "PBP_matched_plays": int(joined["pbp_join"].eq("both").sum()),
        "PBP_unmatched_plays": int(joined["pbp_join"].ne("both").sum()),
        "missing_tracking_target_GSIS": int(joined["tracking_target_gsis_id"].isna().sum()),
        "missing_tracking_passer_GSIS": int(joined["tracking_passer_gsis_id"].isna().sum()),
        "missing_PBP_passer_GSIS": int(joined["passer_player_id"].isna().sum()),
        "eligible_plays_missing_analysis_passer": int((joined["credit_scope_eligible"] & joined["analysis_passer_gsis_id"].isna()).sum()),
        "target_identity_conflicts": int(joined["tracking_target_identity_agrees"].eq(False).sum()),
        "passer_identity_conflicts": int(joined["tracking_passer_identity_agrees"].eq(False).sum()),
        "missing_PBP_receiver_ID": int(joined["receiver_player_id"].isna().sum()),
        "outcome_conflicts": int(joined["outcome_agrees"].eq(False).sum()),
        "missing_PBP_outcomes": int(joined["pbp_outcome"].isna().sum()),
        "charting_matched_tracking_plays": int(joined["charting_join"].eq("both").sum()),
        "credit_scope_eligible_plays": int(joined["credit_scope_eligible"].sum()),
        "CB_observations": len(cb),
        "CB_observations_with_known_credit": int(cb["actual_CB_INT_credit"].notna().sum()),
        "actual_tracked_CB_INT_credits": int(cb["actual_CB_INT_credit"].sum()),
        "source_review_rows": len(disagreements),
        "defined_PBP_pass_universe": len(universe),
        "defined_PBP_passes_with_tracking": int(universe["tracking_available"].sum()),
        "PBP_pass_universe_definition": "REG 2023 weeks 1–18; pass_attempt=1, sack=0, qb_spike=0, not no_play; C/I/IN outcome resolved.",
        "context_pointer": str(pointer_path.relative_to(PROJECT)),
        "source_manifest": pointer["source_manifest"],
        "interception_credit_counts": {k: int(v) for k, v in credit_counts.items()},
        "limitations": [
            "No receiver-CB responsibility inferred; no CB target denominator is available yet.",
            "CB player-play credit is not assigned-target credit or a complete official season total.",
            "Disagreements and missing identities remain flagged, not reconciled by name guessing.",
            "FTN flags remain missing where unavailable and are not causal QB-fault attribution.",
            "PBP credited passer is used for identity context; the tracking Passer role can differ on trick/direct-snap plays.",
            "Selected plays and selected output defenders must be considered in any extension.",
        ],
    }
    (destination / "join_audit.json").write_text(json.dumps(metadata, indent=2) + "\n")
    print(json.dumps(metadata, indent=2))
    print("\nTracking selection against defined PBP attempts:\n" + coverage.to_string())


if __name__ == "__main__":
    main()
