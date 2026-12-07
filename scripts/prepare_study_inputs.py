"""Prepare original-plan extensions from archived sources, without correlations."""

from hashlib import sha256
import json

import numpy as np
import pandas as pd

from prepare_cb_opportunity_context import join_context
from validate_assignment_rules import PROJECT

KEYS = ["gameId", "playId", "cb_id"]


def merge_checked(left, right, on, validate="many_to_one"):
    overlap = set(left.columns).intersection(right.columns).difference(on)
    if overlap:
        raise ValueError(f"Ambiguous join fields: {sorted(overlap)}")
    result = left.merge(right, on=on, how="left", validate=validate)
    if len(result) != len(left):
        raise ValueError("Join changed analysis unit")
    return result


def prepare():
    processed = PROJECT / "data/processed"
    destination = PROJECT / "data/staging/study_completion_2022"
    pointer_path = PROJECT / "data/staging/context/latest.json"
    pointer = json.loads(pointer_path.read_text())
    directory = PROJECT / pointer["staging_directory"]
    paths = [processed / "cb_target_risk_reference_2022.parquet",
             processed / "cb_primary_route_context_2022.parquet",
             processed / "cb_primary_route_release_2022.parquet",
             processed / "cb_primary_target_context_2022.parquet",
             processed / "cb_coverage_cohort_2022.parquet",
             processed / "cb_coverage_validation_2022.parquet",
             directory / "play_context_2022.parquet", directory / "player_id_crosswalk.parquet",
             PROJECT / "data/raw/bdb2025/plays.csv", PROJECT / "data/raw/bdb2025/player_play.csv",
             PROJECT / "data/raw/bdb2025/players.csv", PROJECT / "data/raw/bdb2025/games.csv",
             processed / "cb_attribution_audit_2022.parquet"]
    risk, routes, assignments, geometry, cohort, periods = [pd.read_parquet(p) for p in paths[:6]]
    context, bridge = [pd.read_parquet(p) for p in paths[6:8]]
    joined = join_context(risk, context, bridge)
    for flag in ["outcome_agrees", "target_identity_agrees", "passer_identity_agrees", "CB_credit_agrees"]:
        if not joined[flag].eq(True).all():
            raise ValueError(f"Unresolved context identity: {flag}")
    if not joined.context_join.eq("both").all():
        raise ValueError("Unmatched target context")
    plays = pd.read_csv(paths[8])
    participants = pd.read_csv(paths[9], usecols=["gameId", "playId", "nflId", "routeRan", "inMotionAtBallSnap"])
    if participants.duplicated(["gameId", "playId", "nflId"]).any():
        raise ValueError("Duplicate source player-play")
    ctx = context.loc[context.bdb_game_id.notna()].copy()
    ctx["gameId"] = pd.to_numeric(ctx.bdb_game_id, errors="raise").astype("int64")
    ctx = ctx.rename(columns={"play_id": "playId"})
    # Charted worthy/catchable/drop flags stay descriptive, outside predictions.
    contextual_columns = ["down", "ydstogo", "yardline_100", "yards_gained", "qb_hit",
                          "ftn_n_pass_rushers", "ftn_is_drop", "ftn_is_throw_away"]
    play_columns = ["passLength", "timeToThrow", "offenseFormation", "receiverAlignment",
                    "passLocationType", "playAction", "pff_manZone"]
    joined = merge_checked(joined, ctx[["gameId", "playId"] + contextual_columns], ["gameId", "playId"])
    joined = merge_checked(joined, plays[["gameId", "playId"] + play_columns], ["gameId", "playId"])
    receivers = participants.rename(columns={"nflId": "target_id", "routeRan": "receiver_route",
                                            "inMotionAtBallSnap": "receiver_motion"})
    joined = merge_checked(joined, receivers, ["gameId", "playId", "target_id"])
    joined = merge_checked(joined, geometry[KEYS + ["release_separation_yards"]], KEYS, "one_to_one")
    credit = pd.read_csv(paths[9], usecols=["gameId", "playId", "nflId", "passDefensed"]).rename(columns={"nflId": "cb_id"})
    joined = merge_checked(joined, credit, KEYS, "one_to_one")
    if joined.passDefensed.isna().any() or not joined.passDefensed.isin([0, 1]).all():
        raise ValueError("Unverified pass-defense credit")
    if (joined.passResult.eq("C") & joined.passDefensed.eq(1)).any():
        raise ValueError("Completed pass has PD credit")
    saved_credit = pd.read_parquet(paths[12], columns=KEYS+["passDefensed"])
    verify_credit = joined[KEYS+["passDefensed"]].merge(saved_credit, on=KEYS, validate="one_to_one")
    if not verify_credit.passDefensed_x.eq(verify_credit.passDefensed_y).all():
        raise ValueError("Raw PD flags contradict the existing cohort audit")
    joined["completion"] = joined.passResult.eq("C").astype(int)
    joined["primary_target"] = joined.primary_matchup_targeted.eq(True).fillna(False).astype(bool)
    if (joined.yards_gained.notna() & joined.passResult.eq("I") & joined.yards_gained.ne(0)).any():
        raise ValueError("Incomplete pass has nonzero PBP yardage; review outcome definition")
    if joined.hadInterception.sum() != 57 or len(joined) != 4369:
        raise ValueError("Original full target pool changed")
    if not routes.season.eq(2022).all() or not routes.passResult.isin(["C", "I"]).all():
        raise ValueError("Positioning input scope changed")

    # Preserve ALL recorded primary assignment rows, including missing geometry,
    # interceptions and unknown intended targets. Model eligibility is separate.
    assignment_context = ctx[["gameId", "playId", "passer_player_id", "down", "ydstogo", "yardline_100",
                              "qb_hit", "ftn_n_pass_rushers"]].rename(
        columns={"passer_player_id": "passer_gsis_id"})
    assignments = merge_checked(assignments, assignment_context, ["gameId", "playId"])
    for column in ["offenseFormation", "receiverAlignment", "playAction"]:
        assignments = merge_checked(assignments, plays[["gameId", "playId", column]], ["gameId", "playId"])
    assigned_motion = participants[["gameId", "playId", "nflId", "inMotionAtBallSnap"]].rename(
        columns={"nflId": "assigned_receiver_id", "inMotionAtBallSnap": "assigned_receiver_motion"})
    assignments = merge_checked(assignments, assigned_motion, ["gameId", "playId", "assigned_receiver_id"])
    assignments["target_choice_eligible"] = (
        assignments.assignment_targeted.notna() & assignments.route_context_available
        & assignments.source_teams_consistent & assignments.receiver_depth_available
        & assignments.tracking_teams_consistent.fillna(False))
    assignments["primary_target_outcome"] = assignments.assignment_targeted.astype("Float64")
    if assignments.duplicated(KEYS).any() or joined.duplicated(KEYS).any():
        raise ValueError("Duplicate analysis unit")
    # Raw INT volume includes credited picks outside confirmed receiver matches.
    # Keep it separate from the matched numerator used in assigned-target rates.
    participants_full = pd.read_csv(paths[9], usecols=["gameId", "playId", "nflId", "teamAbbr", "hadInterception"])
    people = pd.read_csv(paths[10], usecols=["nflId", "position"])
    games = pd.read_csv(paths[11], usecols=["gameId", "week"])
    participation = participants_full.merge(people.loc[people.position.eq("CB")], on="nflId", validate="many_to_one")
    pass_plays = plays.loc[plays.passResult.isin(["C", "I", "IN"])
                          & plays.playNullifiedByPenalty.eq("N") & plays.qbSpike.eq(False)]
    participation = participation.merge(pass_plays[["gameId", "playId", "defensiveTeam"]],
                                        on=["gameId", "playId"], validate="many_to_one")
    participation = participation.loc[participation.teamAbbr.eq(participation.defensiveTeam)].rename(columns={"nflId": "cb_id"})
    participation = participation.merge(games, on="gameId", validate="many_to_one")
    if participation.duplicated(KEYS).any():
        raise ValueError("Duplicate defensive pass participation")
    destination.mkdir(parents=True, exist_ok=True)
    outputs = {"targets": joined, "assignments": assignments, "routes": routes,
               "cohort": cohort, "period_cohort": periods, "participation": participation}
    for key, table in outputs.items():
        table.to_parquet(destination / f"{key}.parquet", index=False)
    metadata = {
        "season": 2022, "weeks": [1, 9], "target_records": len(joined),
        "CB_INT_credits": int(joined.hadInterception.sum()),
        "primary_target_records": int(joined.primary_target.sum()),
        "geometry_matched_targets": int(joined.release_separation_yards.notna().sum()),
        "recorded_primary_assignments": len(assignments),
        "unknown_target_status": int(assignments.assignment_targeted.isna().sum()),
        "target_choice_model_eligible": int(assignments.target_choice_eligible.sum()),
        "missing_target_context": joined[contextual_columns + play_columns + ["receiver_route", "receiver_motion"]].isna().sum().astype(int).to_dict(),
        "units": {"targets": "CB-credited INT per recorded primary-or-secondary target assignment",
                  "assignments": "Recorded primary receiver assignment, not every coverage snap"},
        "source_hashes": {str(p.relative_to(PROJECT)): sha256(p.read_bytes()).hexdigest() for p in paths},
        "output_hashes": {str(p.relative_to(PROJECT)): sha256(p.read_bytes()).hexdigest()
                          for p in destination.glob("*.parquet")},
    }
    (destination / "metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
    return metadata


if __name__ == "__main__":
    print(json.dumps(prepare(), indent=2))
