"""Receiver openness and target choice in the larger, selected 2023 sample.

Frozen exploratory protocol: train weeks 1–9, evaluate weeks 10–18; uniform,
receiver/context, and receiver/context plus log(1+nearest included coverage-
defender distance). Target choice is one conditional softmax across the source
receiver candidate set per play. Never infer a responsible CB from proximity.
Only last INPUT coordinates enter; no output, landing, prediction-selection flag,
target-route label, thrown depth, outcome or targeted-role indicator is a feature.
The time boundary remains last input frame, not verified 2022 release timing.
"""

from hashlib import sha256
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import polars as pl
from scipy.optimize import minimize

from audit_bdb2026 import fingerprint
from study_models import Design
from validate_assignment_rules import PROJECT

SEED, DRAWS = 42, 200
NUMERIC = ("own_depth", "own_depth_squared", "lateral_from_center")
CATEGORICAL = ("receiver_id", "receiver_position_bucket", "QB_position", "scheme_position", "down_position")
OPENNESS = "log_nearest_coverage_distance"
MODELS = ("uniform", "receiver_context", "receiver_context_openness")
KEYS = ["game_id", "play_id"]
FORBIDDEN = {"player_role", "player_to_predict", "ball_land_x", "ball_land_y", "pass_result", "targeted",
             "route_of_targeted_receiver", "pass_length_tracking", "air_yards", "tracking_target_nfl_id"}


def input_endpoints(raw):
    """Rescan inputs; do not trust a raw file or cache without checking hashes."""
    inventory = json.loads((PROJECT/"data/staging/bdb2026_audit/source_inventory.json").read_text())
    expected = {row["file"]: row["sha256"] for row in inventory}
    parts, hashes = [], {}
    attributes = ["player_side", "player_role", "player_position", "player_name", "play_direction", "absolute_yardline_number"]
    for path in sorted((raw/"train").glob("input_2023_*.csv")):
        relative = str(path.relative_to(PROJECT))
        observed = fingerprint(path)
        if expected.get(relative) != observed:
            raise ValueError(f"Input differs from archived audit: {relative}")
        hashes[relative] = observed
        frame = pl.read_csv(path, columns=KEYS+["nfl_id", "frame_id", "x", "y"]+attributes, null_values=["NA", "NaN"])
        last = frame.group_by(KEYS+["nfl_id"]).agg(
            pl.col("frame_id").max().alias("last_input_frame"),
            pl.col("x").sort_by("frame_id").last().alias("x"),
            pl.col("y").sort_by("frame_id").last().alias("y"),
            *[expression for c in attributes for expression in [pl.col(c).first(), pl.col(c).n_unique().alias(f"{c}_versions")]])
        if any(last[c].max() != 1 for c in last.columns if c.endswith("_versions")):
            raise ValueError("Changing input metadata")
        parts.append(last.to_pandas().drop(columns=[f"{c}_versions" for c in attributes]))
    if len(parts) != 18:
        raise ValueError("Need all 18 archived 2023 input weeks")
    result = pd.concat(parts, ignore_index=True)
    if result.duplicated(KEYS+["nfl_id"]).any():
        raise ValueError("Duplicate player endpoint")
    if result.groupby(KEYS).last_input_frame.nunique().ne(1).any():
        raise ValueError("Players do not share a common input endpoint")
    if not np.isfinite(result[["x", "y"]]).all(axis=None):
        raise ValueError("Nonfinite endpoint")
    return result, hashes


def receiver_geometry(players):
    records = []
    for (game, play), part in players.groupby(KEYS, sort=True):
        receiver = part.loc[part.player_side.eq("Offense") & part.player_role.isin(["Targeted Receiver", "Other Route Runner"])].copy()
        defenders = part.loc[part.player_side.eq("Defense") & part.player_role.eq("Defensive Coverage")]
        if len(receiver) == 0 or len(defenders) == 0 or receiver.player_role.eq("Targeted Receiver").sum() != 1:
            raise ValueError("Incomplete source candidate or included coverage-defender set")
        distance = np.sqrt(((receiver[["x", "y"]].to_numpy()[:, None, :]
                             - defenders[["x", "y"]].to_numpy()[None, :, :])**2).sum(axis=2))
        receiver["nearest_coverage_distance"] = distance.min(axis=1)
        receiver["included_coverage_defenders"] = len(defenders)
        receiver["receiver_candidates"] = len(receiver)
        # Role defines the outcome/candidate set only. It is dropped before models.
        receiver["targeted"] = receiver.player_role.eq("Targeted Receiver").astype(int)
        records.append(receiver)
    result = pd.concat(records, ignore_index=True).rename(columns={"nfl_id": "receiver_id", "player_name": "receiver_name"})
    return result.drop(columns=["player_role", "player_side"])


def prepare():
    output = PROJECT/"data/processed/study_target_choice_2023"
    output.mkdir(parents=True, exist_ok=True)
    paths = [PROJECT/"scripts/study_target_choice_2023.py",
             PROJECT/"data/staging/bdb2026_context/play_context_tracking_2023.parquet",
             PROJECT/"data/staging/bdb2026_audit/source_inventory.json"]
    cache = output/"receiver_candidates.parquet"
    cache_metadata = output/"preparation_metadata.json"
    if cache.exists() and cache_metadata.exists():
        metadata = json.loads(cache_metadata.read_text())
        wanted = {str(p.relative_to(PROJECT)): fingerprint(p) for p in paths}
        if metadata["preparation_sources"] == wanted and metadata["candidate_sha256"] == fingerprint(cache):
            for relative, expected in metadata["raw_input_hashes"].items():
                if fingerprint(PROJECT/relative) != expected:
                    raise ValueError(f"Changed raw input: {relative}")
            return pd.read_parquet(cache), metadata
    players, hashes = input_endpoints(PROJECT/"data/raw/bdb2026")
    context = pd.read_parquet(paths[1])
    if context.duplicated(KEYS).any():
        raise ValueError("Duplicate joined play context")
    columns = KEYS+["week_tracking", "season_tracking", "credit_scope_eligible", "analysis_passer_gsis_id",
        "team_coverage_man_zone", "down_pbp", "yardline_100", "tracking_target_nfl_id", "pass_result"]
    eligible = context.loc[context.credit_scope_eligible & context.season_tracking.eq(2023), columns]
    included = players.merge(eligible[KEYS], on=KEYS, how="inner", validate="many_to_one")
    rows = receiver_geometry(included).merge(eligible, on=KEYS, validate="many_to_one")
    if len(eligible) != 14107 or rows.groupby(KEYS).targeted.sum().ne(1).any():
        raise ValueError("Eligible play universe changed")
    actual = rows.loc[rows.targeted.eq(1)]
    if not actual.receiver_id.eq(actual.tracking_target_nfl_id).all():
        raise ValueError("Source target identities disagree")
    if not rows.analysis_passer_gsis_id.notna().all():
        raise ValueError("Unresolved actual passer identity")
    if not rows.play_direction.isin(["left", "right"]).all():
        raise ValueError("Unknown play direction")
    expected_los = np.where(rows.play_direction.eq("right"), 110-rows.yardline_100, 10+rows.yardline_100)
    np.testing.assert_allclose(rows.absolute_yardline_number, expected_los, atol=1e-5)
    sign = np.where(rows.play_direction.eq("right"), 1, -1)
    rows["own_depth"] = sign*(rows.x-rows.absolute_yardline_number)
    rows["own_depth_squared"] = rows.own_depth**2
    rows["lateral_from_center"] = (rows.y-53.3/2).abs()
    rows[OPENNESS] = np.log1p(rows.nearest_coverage_distance)
    rows["receiver_position_bucket"] = rows.player_position.where(rows.player_position.isin(["WR", "TE", "RB", "FB", "QB"]), "Other")
    rows["QB_position"] = rows.analysis_passer_gsis_id.astype("string")+":"+rows.receiver_position_bucket
    rows["scheme_position"] = rows.team_coverage_man_zone.astype("string").fillna("Unknown")+":"+rows.receiver_position_bucket
    rows["down_position"] = rows.down_pbp.astype("string").fillna("Unknown")+":"+rows.receiver_position_bucket
    rows["week"] = rows.week_tracking
    rows["period"] = np.where(rows.week.le(9), "early", "late")
    # Keep outcomes in the play audit, outside the modeling checkpoint.
    play_audit = rows.groupby(KEYS+["week", "period", "pass_result"]).agg(
        receiver_candidates=("receiver_id", "size"), targets=("targeted", "sum"),
        included_defenders=("included_coverage_defenders", "first")).reset_index()
    rows = rows.drop(columns=["tracking_target_nfl_id", "pass_result", "credit_scope_eligible", "season_tracking", "week_tracking"])
    rows = rows.sort_values(KEYS+["receiver_id"], kind="stable").reset_index(drop=True)
    rows.to_parquet(cache, index=False)
    play_audit.to_csv(output/"candidate_play_audit.csv", index=False)
    scope = play_audit.groupby("period").agg(plays=("play_id", "size"), games=("game_id", "nunique"),
        receiver_candidates=("receiver_candidates", "sum")).reset_index()
    scope.to_csv(output/"period_support.csv", index=False)
    metadata = {"season": 2023, "eligible_plays": len(play_audit), "receiver_candidates": len(rows),
        "scope": scope.to_dict("records"), "preparation_sources": {str(p.relative_to(PROJECT)): fingerprint(p) for p in paths},
        "raw_input_hashes": hashes, "candidate_sha256": fingerprint(cache),
        "source_selection": "Included tracking throws only; 14,107 of the earlier defined 18,248 PBP attempts",
        "CB_assignments_inferred": False, "post_throw_outputs_used": False, "boundary": "last input frame",
        "LOS_checked_against_PBP": True, "target_identity_checks_passed": True}
    cache_metadata.write_text(json.dumps(metadata, indent=2)+"\n")
    return rows, metadata


def layout(rows):
    new = ~rows[KEYS].eq(rows[KEYS].shift()).all(axis=1).to_numpy()
    starts = np.flatnonzero(new)
    return starts, np.diff(np.r_[starts, len(rows)])


def choice_probabilities(eta, starts, sizes):
    maximum = np.maximum.reduceat(eta, starts)
    exponent = np.exp(eta-np.repeat(maximum, sizes))
    denominator = np.add.reduceat(exponent, starts)
    return exponent/np.repeat(denominator, sizes), maximum+np.log(denominator)


def choice_objective(beta, x, y, starts, sizes, case_weights, penalties):
    eta = np.asarray(x@beta).ravel()
    p, normalizer = choice_probabilities(eta, starts, sizes)
    weighted_rows = np.repeat(case_weights, sizes)
    loss = np.dot(case_weights, normalizer)-np.dot(weighted_rows*y, eta)+.5*np.dot(penalties, beta**2)
    gradient = np.asarray(x.T@(weighted_rows*(p-y))).ravel()+penalties*beta
    return float(loss), gradient


class ChoiceModel:
    def __init__(self, train, test, openness=False):
        self.train, self.test = train, test
        numeric = NUMERIC+((OPENNESS,) if openness else ())
        if (set(numeric)|set(CATEGORICAL)) & FORBIDDEN:
            raise ValueError("Forbidden target/outcome feature")
        self.design = Design.fit(train, numeric, CATEGORICAL)
        for i, name in enumerate(self.design.names):
            if name.startswith("receiver_id=") or name.startswith("QB_position="):
                self.design.penalties[i] = 10.
        self.x, _ = self.design.transform(train)
        self.test_x, self.unseen = self.design.transform(test)
        self.starts, self.sizes = layout(train)
        self.test_starts, self.test_sizes = layout(test)
        self.y = train.targeted.to_numpy(float)
        if not np.isin(self.y, [0, 1]).all() or not np.add.reduceat(self.y, self.starts).tolist() == [1.]*len(self.starts):
            raise ValueError("Need one target per choice set")
        self.beta = np.zeros(self.x.shape[1])
        self.openness = openness

    def fit_predict(self, train_weights):
        train_weights = np.asarray(train_weights, float)
        if train_weights.shape != (len(self.starts),) or not np.isfinite(train_weights).all() or (train_weights <= 0).any():
            raise ValueError("Need aligned positive training-play weights")
        args = (self.x, self.y, self.starts, self.sizes, train_weights, self.design.penalties)
        fit = minimize(choice_objective, self.beta, args=args, jac=True, method="L-BFGS-B",
                       options={"maxiter": 1000, "maxls": 80, "ftol": 1e-11, "gtol": 1e-6})
        if not fit.success or not np.isfinite(fit.x).all():
            raise RuntimeError(f"Conditional-choice fit failed: {fit.message}")
        self.beta = fit.x
        eta = np.asarray(self.test_x@fit.x).ravel()
        p, _ = choice_probabilities(eta, self.test_starts, self.test_sizes)
        diagnostics = {"converged": bool(fit.success), "iterations": int(fit.nit),
                       "maximum_gradient": float(np.abs(fit.jac).max()),
                       "maximum_gradient_per_training_play_weight": float(np.abs(fit.jac).max()/train_weights.sum())}
        return p, diagnostics

    def openness_beta(self):
        if not self.openness:
            return np.nan
        index = self.design.names.index(OPENNESS)
        return float(self.beta[index]/self.design.scales[list(self.design.numeric).index(OPENNESS)])


def metrics(rows, probabilities, case_weights):
    starts, sizes = layout(rows)
    p, y = np.asarray(probabilities, float), rows.targeted.to_numpy(float)
    case_weights = np.asarray(case_weights, float)
    if case_weights.shape != (len(starts),) or not np.isfinite(case_weights).all() or (case_weights <= 0).any():
        raise ValueError("Need aligned positive evaluation-play weights")
    if not np.isfinite(p).all() or (p < 0).any() or (p > 1).any():
        raise ValueError("Invalid choice probability")
    np.testing.assert_allclose(np.add.reduceat(p, starts), 1, atol=1e-10)
    if not np.isin(y, [0, 1]).all() or not np.add.reduceat(y, starts).tolist() == [1.]*len(starts):
        raise ValueError("Need one actual target per evaluated play")
    maximum = np.maximum.reduceat(p, starts)
    tied = np.isclose(p, np.repeat(maximum, sizes), rtol=0, atol=1e-12)
    tie_count = np.add.reduceat(tied.astype(float), starts)
    accuracy = np.add.reduceat(y*tied, starts)/tie_count
    log_loss = np.add.reduceat(-y*np.log(np.maximum(p, 1e-15)), starts)
    brier = np.add.reduceat((p-y)**2, starts)
    return {"multiclass_log_loss": float(np.average(log_loss, weights=case_weights)),
            "multiclass_brier": float(np.average(brier, weights=case_weights)),
            "tie_adjusted_top1_accuracy": float(np.average(accuracy, weights=case_weights))}


def run(repetitions=DRAWS, seed=SEED):
    if repetitions < 2:
        raise ValueError("Need at least two draws")
    rows, preparation = prepare()
    train, test = [rows.loc[mask].reset_index(drop=True) for mask in [rows.week.le(9), rows.week.ge(10)]]
    if set(train.game_id) & set(test.game_id):
        raise ValueError("Overlapping training/evaluation games")
    models = {name: ChoiceModel(train, test, openness=name.endswith("_openness")) for name in MODELS if name != "uniform"}
    train_starts, train_sizes = layout(train)
    test_starts, test_sizes = layout(test)
    early_games, late_games = pd.Index(sorted(train.game_id.unique())), pd.Index(sorted(test.game_id.unique()))
    train_game = early_games.get_indexer(train.iloc[train_starts].game_id)
    test_game = late_games.get_indexer(test.iloc[test_starts].game_id)
    uniform = 1/np.repeat(test_sizes.astype(float), test_sizes)
    def evaluate(ew, lw, retain=False):
        records, predictions, diagnostics, coefficients = [], {}, {}, []
        for name in MODELS:
            if name == "uniform":
                p = uniform
            else:
                p, fit = models[name].fit_predict(ew[train_game])
                diagnostics[name] = fit
            predictions[name] = p
            for statistic, value in metrics(test, p, lw[test_game]).items():
                records.append({"model": name, "statistic": statistic, "estimate": value})
            if retain and name != "uniform":
                coefficients.extend({"model": name, "feature": feature, "coefficient": float(beta)}
                                    for feature, beta in zip(models[name].design.names, models[name].beta))
        beta = models["receiver_context_openness"].openness_beta()
        records.extend([{"model": "receiver_context_openness", "statistic": "log_distance_coefficient", "estimate": beta},
            {"model": "receiver_context_openness", "statistic": "conditional_odds_ratio_2_to_3_yards", "estimate": float(np.exp(beta*np.log(4/3)))}])
        frame = pd.DataFrame(records)
        for statistic in ["multiclass_log_loss", "multiclass_brier", "tie_adjusted_top1_accuracy"]:
            a = frame.loc[frame.model.eq("receiver_context_openness") & frame.statistic.eq(statistic), "estimate"].item()
            b = frame.loc[frame.model.eq("receiver_context") & frame.statistic.eq(statistic), "estimate"].item()
            records.append({"model": "openness_minus_context", "statistic": statistic, "estimate": a-b})
        return records, predictions, diagnostics, coefficients
    points, predictions, diagnostics, coefficients = evaluate(np.ones(len(early_games)), np.ones(len(late_games)), retain=True)
    output = PROJECT/"data/processed/study_target_choice_2023"
    predicted = test[KEYS+["receiver_id", "receiver_name", "targeted", "nearest_coverage_distance"]].copy()
    for name, p in predictions.items():
        predicted[name] = p
    predicted.to_parquet(output/"heldout_target_probabilities.parquet", index=False)
    pd.DataFrame(coefficients).to_csv(output/"model_coefficients.csv", index=False)
    (output/"fit_diagnostics.json").write_text(json.dumps(diagnostics, indent=2)+"\n")
    preprocessing = {name: {"numeric": list(model.design.numeric), "categorical": list(model.design.categorical),
        "medians": model.design.medians.tolist(), "scales": model.design.scales.tolist(),
        "levels": model.design.levels, "unseen_evaluation_categories": model.unseen} for name, model in models.items()}
    (output/"preprocessing.json").write_text(json.dumps(preprocessing, indent=2)+"\n")
    rng = np.random.default_rng(seed)
    sampled = []
    for i in range(repetitions):
        ew = rng.dirichlet(np.ones(len(early_games)))*len(early_games)
        lw = rng.dirichlet(np.ones(len(late_games)))*len(late_games)
        current, _, _, _ = evaluate(ew, lw)
        sampled.extend(row | {"draw": i} for row in current)
        if (i+1) % 20 == 0:
            print(f"2023 receiver-choice refits {i+1}/{repetitions}", flush=True)
    draws = pd.DataFrame(sampled)
    groups = draws.groupby(["model", "statistic"]).estimate
    bands = groups.agg(valid_draws="count").reset_index()
    bands["credible_lower_95"], bands["credible_upper_95"] = groups.quantile(.025).to_numpy(), groups.quantile(.975).to_numpy()
    summary = pd.DataFrame(points).merge(bands, on=["model", "statistic"], validate="one_to_one")
    summary["undefined_draws"] = repetitions-summary.valid_draws
    summary.to_csv(output/"target_choice_results.csv", index=False)
    draws.to_parquet(output/"target_choice_draws.parquet", index=False)
    calibration = []
    for name, p in predictions.items():
        bins = pd.cut(p, [0, .05, .1, .2, .3, .5, .75, 1.000001], include_lowest=True)
        c = pd.DataFrame({"probability": p, "targeted": test.targeted, "bin": bins}).groupby("bin", observed=False).agg(
            candidates=("targeted", "size"), mean_probability=("probability", "mean"), observed_target_frequency=("targeted", "mean")).reset_index()
        c["model"] = name
        c["bin"] = c["bin"].astype(str)
        calibration.append(c)
    pd.concat(calibration, ignore_index=True).to_csv(output/"heldout_calibration.csv", index=False)
    figdir = PROJECT/"reports/figures/study_target_choice_2023"
    figdir.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(6, 4), layout="constrained")
    for c in calibration:
        ax.plot(c.mean_probability, c.observed_target_frequency, marker="o", label=c.model.iloc[0])
    ax.plot([0, 1], [0, 1], color="#89939a", ls="--")
    ax.set(xlabel="Predicted receiver target probability", ylabel="Observed target frequency", title="2023 held-out receiver-choice calibration")
    ax.legend(fontsize=8)
    for suffix in ["png", "svg"]:
        fig.savefig(figdir/f"target_choice_calibration.{suffix}", dpi=180)
    plt.close(fig)
    metadata = {"season": 2023, "train_weeks": [1, 9], "evaluation_weeks": [10, 18],
        "eligible_plays": preparation["eligible_plays"], "receiver_candidates": len(rows), "scope": preparation["scope"],
        "draws": repetitions, "seed": seed, "models": list(MODELS),
        "fixed_penalties": {"context": 2, "receiver_and_QB_position": 10},
        "coefficients_refitted_every_draw": True, "preprocessing_fixed_within_early_period": True,
        "CB_assignments_inferred": False, "independent_CB_tracking_replication_completed": False,
        "source_hashes": {str(p.relative_to(PROJECT)): fingerprint(p) for p in [
            PROJECT/"scripts/study_target_choice_2023.py", PROJECT/"scripts/study_models.py", output/"preparation_metadata.json", output/"receiver_candidates.parquet"]},
        "limitations": ["Receiver-choice evidence is a separate mechanism analysis, not a CB coverage grade or assigned-CB INT replication.",
            "The source includes selected 2023 throws and included coverage defenders; neither is a complete field/attempt census.",
            "Last input geometry can reflect decisions already in progress; association is not causal deterrence or a pre-snap forecast.",
            "No thrown depth, landing coordinate, output-selection flag, targeted role, target route or pass outcome enters the feature design.",
            "Receiver identity is season-specific; unseen later receiver/QB-position categories receive zero identity effect.",
            "QB/down/scheme appear as position interactions because play-constant additive effects cancel in conditional choice.",
            "The odds ratio holds other candidate features fixed; it is a model association, not a physical intervention effect.",
            "Independent-period game draws refit coefficients but do not resolve source selection, assignment truth or cross-game dependence."]}
    (output/"metadata.json").write_text(json.dumps(metadata, indent=2)+"\n")
    return summary


if __name__ == "__main__":
    print(run().to_string(index=False))
