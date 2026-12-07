"""Conditional game-weight uncertainty for the descriptive 2023 passer supplement."""

from hashlib import sha256
import json

import numpy as np
import pandas as pd

from validate_assignment_rules import PROJECT


METRICS = ["worthy_per_100_attempts", "INT_per_100_attempts", "INT_pct_among_worthy"]
COUNTS = ["attempts", "worthy_throws", "interceptions", "worthy_INTs"]


def rates(counts):
    """Last axis: attempts, worthy throws, all INTs, worthy INTs."""
    result = []
    for numerator, denominator in [(1, 0), (2, 0), (3, 1)]:
        rate = np.divide(counts[..., numerator], counts[..., denominator],
                         out=np.full(counts.shape[:-1], np.nan), where=counts[..., denominator] > 0)
        result.append(100 * rate)
    return np.stack(result, axis=-1)


def calculate(rows, repetitions=1000, seed=42, minimum_attempts=100):
    if rows.duplicated(["game_id", "play_id"]).any():
        raise ValueError("Duplicate pass-attempt identity")
    known = rows.loc[rows["charted_interception_worthy"].notna()].copy()
    if known["passer_player_id"].isna().any():
        raise ValueError("Missing passer identity")
    if known["actual_interception"].isna().any():
        raise ValueError("Unknown actual outcome")
    known["worthy_INT"] = known["charted_interception_worthy"] & known["actual_interception"]
    game_counts = known.groupby(["game_id", "passer_player_id"], sort=True).agg(
        attempts=("play_id", "size"), worthy_throws=("charted_interception_worthy", "sum"),
        interceptions=("actual_interception", "sum"), worthy_INTs=("worthy_INT", "sum"))
    totals = game_counts.groupby("passer_player_id").sum()
    selected = totals.loc[totals["attempts"].ge(minimum_attempts)].copy()
    if selected.empty:
        raise ValueError("No passers meet the fixed descriptive cohort threshold")
    game_ids = pd.Index(sorted(known["game_id"].unique()))
    passer_ids = selected.index
    full_index = pd.MultiIndex.from_product([game_ids, passer_ids], names=game_counts.index.names)
    blocks = game_counts.reindex(full_index, fill_value=0)[COUNTS].to_numpy(float).reshape(
        len(game_ids), len(passer_ids), len(COUNTS))
    rng = np.random.default_rng(seed)
    weights = rng.dirichlet(np.ones(len(game_ids)), size=repetitions) * len(game_ids)
    if not (weights > 0).all():
        raise ValueError("Expected positive game weights")
    weighted = (weights @ blocks.reshape(len(game_ids), -1)).reshape(repetitions, len(passer_ids), len(COUNTS))
    draws = rates(weighted)
    point = rates(blocks.sum(axis=0))
    summary = selected.reset_index()
    names = known.groupby("passer_player_id")["passer_player_name"].first()
    summary.insert(1, "passer", summary["passer_player_id"].map(names))
    summary["games_with_attempts"] = (blocks[:, :, 0] > 0).sum(axis=0)
    summary["games_with_worthy_throws"] = (blocks[:, :, 1] > 0).sum(axis=0)
    summary["largest_game_share_of_worthy_throws"] = np.divide(
        blocks[:, :, 1].max(axis=0), blocks[:, :, 1].sum(axis=0),
        out=np.full(len(passer_ids), np.nan), where=blocks[:, :, 1].sum(axis=0) > 0)
    summary["unflagged_INTs"] = summary["interceptions"] - summary["worthy_INTs"]
    for j, metric in enumerate(METRICS):
        summary[metric] = point[:, j]
        valid = np.isfinite(draws[:, :, j])
        bounds = np.full((2, len(passer_ids)), np.nan)
        for i in range(len(passer_ids)):
            if valid[:, i].any():
                bounds[:, i] = np.quantile(draws[valid[:, i], i, j], [.025, .975])
        summary[f"{metric}_lower_95"] = bounds[0]
        summary[f"{metric}_upper_95"] = bounds[1]
        summary[f"{metric}_valid_draws"] = valid.sum(axis=0)
    # Pooled reference includes every known-charting passer, even those below 100 attempts.
    pooled_game = game_counts.groupby("game_id").sum().reindex(game_ids)[COUNTS].to_numpy(float)
    pooled_point = rates(pooled_game.sum(axis=0))
    pooled_draws = rates(weights @ pooled_game)
    pooled = pd.DataFrame({"metric": METRICS, "estimate": pooled_point,
                           "lower_95": np.quantile(pooled_draws, .025, axis=0),
                           "upper_95": np.quantile(pooled_draws, .975, axis=0)})
    pooled["known_attempts"] = len(known)
    pooled["worthy_throws"] = int(known["charted_interception_worthy"].sum())
    pooled["actual_INTs"] = int(known["actual_interception"].sum())
    pooled["worthy_INTs"] = int(known["worthy_INT"].sum())
    saved_draws = pd.DataFrame(draws.reshape(-1, len(METRICS)), columns=METRICS)
    saved_draws.insert(0, "passer_player_id", np.tile(passer_ids.to_numpy(), repetitions))
    saved_draws.insert(0, "draw", np.repeat(np.arange(repetitions), len(passer_ids)))
    audit = {"method": "Bayesian bootstrap with shared positive Dirichlet(1) observed-game weights",
             "known_charting_attempts": len(known), "unknown_charting_attempts_excluded": len(rows) - len(known),
             "observed_games": len(game_ids), "fixed_passer_cohort": len(passer_ids),
             "minimum_original_attempts": minimum_attempts, "repetitions": repetitions, "seed": seed,
             "bands": "Conditional 2.5th/97.5th percentiles, in percentage points",
             "within_game_throws_share_weight": True, "same_game_weights_across_passers_and_metrics": True,
             "pooled_reference_uses_all_passers": True,
             "passers_with_at_most_one_worthy_event_game": int(summary["games_with_worthy_throws"].le(1).sum()),
             "undefined_passer_metric_draws": int((~np.isfinite(draws)).sum()),
             "limitations": ["Conditional on observed games, events and retrospective source labels.",
                             "Not predictive uncertainty or a causal allocation to QB fault, CB skill or luck.",
                             "Positive weights retain sparse support but do not generate unseen events.",
                             "No multiple-passer significance ranking or future expected-INT model fitted."]}
    return summary, pooled, saved_draws, audit


def plot_summary(summary, pooled):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    displayed = summary.sort_values("attempts", ascending=False, kind="stable").head(12)
    metric = "INT_pct_among_worthy"
    y = np.arange(len(displayed))
    fig, ax = plt.subplots(figsize=(10, 6.7))
    ax.hlines(y, displayed[f"{metric}_lower_95"], displayed[f"{metric}_upper_95"],
               color="#718494", lw=2, label="Conditional 95% Bayesian-bootstrap band")
    ax.scatter(displayed[metric], y, color="#176f83", s=40, zorder=3, label="Observed rate")
    reference = pooled.loc[pooled["metric"].eq(metric), "estimate"].iloc[0]
    ax.axvline(reference, color="#a06638", ls="--", lw=1.5,
               label=f"All-passer pooled rate: {reference:.1f}% (reference only)")
    labels = [f"{r.passer} ({int(r.worthy_INTs)}/{int(r.worthy_throws)})"
              for r in displayed.itertuples()]
    ax.set_yticks(y, labels)
    ax.set(xlim=(0, 100), ylim=(len(y) - .5, -.5),
           xlabel="Actual INTs per 100 charted interception-worthy throws",
           ylabel="Passer (worthy INTs / worthy throws)",
           title="2023: outcomes of charted interception-worthy throws\n"
                 "Twelve passers with most eligible attempts; all defensive positions")
    ax.grid(axis="x", alpha=.15)
    ax.legend(loc="upper center", bbox_to_anchor=(.5, -.11), fontsize=8)
    fig.text(.5, .015, "Observed-game reweighting; conditional on charting. No QB-fault, CB-skill or luck allocation.",
             ha="center", fontsize=8)
    fig.tight_layout(rect=[0, .07, 1, 1])
    destination = PROJECT / "reports/figures"
    destination.mkdir(parents=True, exist_ok=True)
    for suffix in ["png", "svg"]:
        fig.savefig(destination / f"passer_opportunity_uncertainty_2023.{suffix}", dpi=180, bbox_inches="tight")
    plt.close(fig)


def main():
    source = PROJECT / "data/processed/interception_opportunities_2023.parquet"
    summary, pooled, draws, audit = calculate(pd.read_parquet(source))
    destination = PROJECT / "data/processed"
    summary.to_csv(destination / "passer_opportunity_uncertainty_2023.csv", index=False)
    pooled.to_csv(destination / "pooled_opportunity_uncertainty_2023.csv", index=False)
    draws.to_parquet(destination / "passer_opportunity_draws_2023.parquet", index=False)
    plot_summary(summary, pooled)
    audit["source_hashes"] = {str(p.relative_to(PROJECT)): sha256(p.read_bytes()).hexdigest()
                              for p in [source, PROJECT / "scripts/passer_opportunity_uncertainty.py",
                                        PROJECT / "docs/interception_opportunity_specification.md"]}
    (destination / "passer_opportunity_uncertainty_2023_metadata.json").write_text(json.dumps(audit, indent=2) + "\n")
    print(json.dumps(audit, indent=2))
    print(pooled.to_string(index=False))
    columns = ["passer", "attempts", "worthy_throws", "worthy_INTs", "games_with_worthy_throws",
               "INT_pct_among_worthy", "INT_pct_among_worthy_lower_95", "INT_pct_among_worthy_upper_95"]
    print(summary.sort_values("attempts", ascending=False)[columns].head(12).to_string(index=False))


if __name__ == "__main__":
    main()
