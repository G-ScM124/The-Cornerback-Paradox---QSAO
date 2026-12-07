"""Join archived 2022 FTN flags to the existing fixed-cohort CB target records.

Preserve actual source CB credit; a play-level INT is not credited to every CB.
No assignment is inferred and no new coverage score or correlation is fitted.
"""

from hashlib import sha256
import json

import pandas as pd

from validate_assignment_rules import PROJECT


KEYS = ["gameId", "playId"]


def join_context(records, context, bridge):
    if records.duplicated(KEYS + ["cb_id"]).any():
        raise ValueError("Duplicate CB target records")
    primary = records["target_id"].eq(records["pff_primaryDefensiveCoverageMatchupNflId"])
    secondary = records["target_id"].eq(records["pff_secondaryDefensiveCoverageMatchupNflId"])
    if not (records["target_id"].notna() & (primary | secondary)).all():
        raise ValueError("Record is not a confirmed primary-or-secondary target assignment")
    if not records["hadInterception"].isin([0, 1]).all():
        raise ValueError("Unknown source CB interception credit")
    if bridge["nfl_id"].duplicated().any():
        raise ValueError("Conflicting numeric player crosswalk")
    ctx = context.loc[context["bdb_game_id"].notna()].copy()
    numeric_id = pd.to_numeric(ctx["bdb_game_id"], errors="raise")
    if not numeric_id.mod(1).eq(0).all():
        raise ValueError("Noninteger numeric game ID")
    ctx["gameId"] = numeric_id.astype("int64")
    ctx = ctx.rename(columns={"play_id": "playId"})
    if ctx.duplicated(KEYS).any():
        raise ValueError("Duplicate context play identities")
    outcome_flags = ctx[["complete_pass", "incomplete_pass", "interception"]].eq(1)
    ctx["PBP_pass_result"] = outcome_flags.idxmax(axis=1).map(
        {"complete_pass": "C", "incomplete_pass": "I", "interception": "IN"}).where(outcome_flags.sum(axis=1).eq(1))
    columns = KEYS + ["PBP_pass_result", "ftn_is_interception_worthy", "charting_join",
                      "passer_player_id", "receiver_player_id", "interception_player_id"]
    result = records.merge(ctx[columns], on=KEYS, how="left", validate="many_to_one", indicator="context_join")
    result["charted_interception_worthy"] = result["ftn_is_interception_worthy"].astype("boolean")
    result["actual_CB_interception"] = result["hadInterception"].eq(1)
    result["charting_known"] = result["charted_interception_worthy"].notna()
    if (result["charting_known"] & ~result["charting_join"].eq("both")).any():
        raise ValueError("Flag without matching charting")
    lookup = bridge.set_index("nfl_id")["gsis_id"]
    result["cb_gsis_id"] = result["cb_id"].map(lookup)
    result["target_gsis_id"] = result["target_id"].map(lookup)
    result["outcome_agrees"] = result["passResult"].eq(result["PBP_pass_result"]).astype("boolean").where(
        result["PBP_pass_result"].notna())
    for name, left, right in [("target_identity_agrees", "target_gsis_id", "receiver_player_id"),
                               ("passer_identity_agrees", "passer_gsis_id", "passer_player_id")]:
        known = result[left].notna() & result[right].notna()
        result[name] = result[left].eq(result[right]).astype("boolean").where(known)
    actual_play_INT = result["PBP_pass_result"].eq("IN")
    credit_known = (~actual_play_INT & result["PBP_pass_result"].notna()) | (
        actual_play_INT & result["cb_gsis_id"].notna() & result["interception_player_id"].notna())
    PBP_CB_credit = actual_play_INT & result["cb_gsis_id"].eq(result["interception_player_id"])
    result["CB_credit_agrees"] = result["actual_CB_interception"].eq(PBP_CB_credit).astype("boolean").where(credit_known)
    return result.drop(columns="ftn_is_interception_worthy")


def main():
    pointer_path = PROJECT / "data/staging/context/latest.json"
    pointer = json.loads(pointer_path.read_text())
    context_dir = PROJECT / pointer["staging_directory"]
    context_path = context_dir / "play_context_2022.parquet"
    bridge_path = context_dir / "player_id_crosswalk.parquet"
    risk_path = PROJECT / "data/processed/cb_target_risk_reference_2022.parquet"
    cohort_path = PROJECT / "data/processed/cb_coverage_cohort_2022.parquet"
    risk = pd.read_parquet(risk_path)
    cohort = pd.read_parquet(cohort_path)
    original = risk.merge(cohort[["cb_id"]], on="cb_id", validate="many_to_one")
    joined = join_context(original, pd.read_parquet(context_path), pd.read_parquet(bridge_path))
    quality = ["outcome_agrees", "target_identity_agrees", "passer_identity_agrees", "CB_credit_agrees"]
    for flag in quality:
        if joined[flag].eq(False).any():
            raise ValueError(f"Confirmed {flag} conflict; review before saving analytical checkpoint")
    if not joined["context_join"].eq("both").all():
        raise ValueError("Unmatched context records")
    if len(joined) != len(original):
        raise ValueError("Join changed target-record count")
    pd.testing.assert_series_equal(joined["hadInterception"], original["hadInterception"])
    if joined.groupby(KEYS)["actual_CB_interception"].sum().gt(1).any():
        raise ValueError("More than one cohort CB credited on a play")
    destination = PROJECT / "data/processed"
    joined.to_parquet(destination / "cb_assigned_opportunity_records_2022.parquet", index=False)
    audit = joined.groupby("passResult").agg(
        assigned_target_records=("cb_id", "size"), charting_known=("charted_interception_worthy", "count"),
        actual_CB_interceptions=("actual_CB_interception", "sum"))
    audit.to_csv(destination / "cb_assigned_opportunity_availability_2022.csv")
    metadata = {"prepared_date": "2026-12-06", "season": 2022, "weeks": [1, 9],
                "fixed_CBs": int(joined["cb_id"].nunique()), "assigned_target_records": len(joined),
                "distinct_plays": len(joined[KEYS].drop_duplicates()),
                "actual_CB_interceptions": int(joined["actual_CB_interception"].sum()),
                "charting_known": int(joined["charting_known"].sum()),
                "unknown_identity_or_outcome_checks": {f: int(joined[f].isna().sum()) for f in quality},
                "source_manifest": pointer["source_manifest"], "unit": "Recorded primary-or-secondary CB target assignment",
                "new_assignments_inferred": False, "coverage_model_refitted": False,
                "2022_assignment_final_test_scored": False,
                "source_hashes": {str(p.relative_to(PROJECT)): sha256(p.read_bytes()).hexdigest()
                                  for p in [context_path, bridge_path, risk_path, cohort_path,
                                            PROJECT / "scripts/prepare_cb_opportunity_context.py"]},
                "limitations": ["Exploratory context bridge after the 2023 descriptive supplement.",
                                "A shared play may contribute multiple CB assignment records.",
                                "A play-level worthy flag does not identify exclusive individual CB opportunity or QB fault.",
                                "Returning to 2022 weeks 1–9 is not a 2023 coverage replication."]}
    (destination / "cb_assigned_opportunity_records_2022_metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
    print(audit.to_string())
    print(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    main()
