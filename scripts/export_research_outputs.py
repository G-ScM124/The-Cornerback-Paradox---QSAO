"""Export the existing 2022 comparison table and figure without refitting models.

Run from the project environment after notebook 03 has saved its checkpoints:
    uv run --locked python scripts/export_research_outputs.py
"""

from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt


PROJECT = Path(__file__).resolve().parents[1]
SCORE = "context_receiver_adjusted_separation"


def build_research_table(processed):
    """Join the fixed coverage cohort to its recorded broader INT assignments."""
    cohort = pd.read_parquet(processed / "cb_coverage_cohort_2022.parquet")
    attribution = pd.read_parquet(processed / "cb_attribution_audit_2022.parquet")
    if not cohort["cb_id"].is_unique:
        raise ValueError("The saved coverage cohort must have unique CB IDs")
    if attribution.duplicated(["gameId", "playId", "cb_id"]).any():
        raise ValueError("Attribution must contain one record per CB and play")
    if not attribution["passResult"].isin(["C", "I", "IN"]).all():
        raise ValueError("Attribution includes ineligible pass outcomes")
    if not attribution["playNullifiedByPenalty"].eq("N").all():
        raise ValueError("Attribution includes nullified or unknown-status plays")
    primary = attribution["primary_matchup_targeted"].eq(True).fillna(False)
    secondary_id = "pff_secondaryDefensiveCoverageMatchupNflId"
    secondary = (
        attribution[secondary_id].notna()
        & attribution["target_id"].notna()
        & attribution[secondary_id].eq(attribution["target_id"])
    )
    rates = attribution.loc[primary | secondary].groupby("cb_id").agg(
        assigned_targets=("playId", "size"),
        cb_interceptions=("hadInterception", "sum"),
    ).reset_index()
    rates["interceptions_per_100_targets"] = (
        100 * rates["cb_interceptions"] / rates["assigned_targets"]
    )
    table = cohort[["cb_id", "cb_name", SCORE]].merge(
        rates, on="cb_id", how="left", validate="one_to_one"
    ).merge(
        cohort[["cb_id", "non_int_targets", "passes_defended", "pass_defenses_per_100"]],
        on="cb_id", how="left", validate="one_to_one",
    )
    numeric = table.drop(columns="cb_name").to_numpy(dtype=float)
    if table.isna().any().any() or not np.isfinite(numeric).all():
        raise ValueError("Comparison records require complete, finite values")
    if table[["assigned_targets", "non_int_targets"]].le(0).any().any():
        raise ValueError("Both event rates require positive target counts")
    np.testing.assert_allclose(
        table["pass_defenses_per_100"],
        100 * table["passes_defended"] / table["non_int_targets"],
    )
    return table


def save_comparison_figure(table, figures):
    """Save the same two-panel figure constructed in the analysis session."""
    figures.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(1, 2, figsize=(12, 5), sharex=True)
    panels = [
        ("interceptions_per_100_targets", "Interception rate",
         "CB interceptions per 100 primary-or-secondary targets"),
        ("pass_defenses_per_100", "Non-interception pass-defense rate",
         "Pass defenses per 100 non-INT primary targets"),
    ]
    for ax, (column, title, ylabel) in zip(axes, panels):
        ax.scatter(table[SCORE], table[column], alpha=0.65)
        ax.axvline(0, color="grey", linestyle="--", linewidth=1)
        ax.set_title(title)
        ax.set_xlabel("Adjusted release separation (yards)\nLower = tighter")
        ax.set_ylabel(ylabel)
    fig.suptitle(f"2022 weeks 1–9: {len(table)} cornerbacks")
    fig.tight_layout()
    for extension in ["png", "svg"]:
        fig.savefig(figures / f"coverage_outcomes_2022.{extension}",
                    dpi=300, bbox_inches="tight")
    plt.close(fig)


def main():
    processed = PROJECT / "data/processed"
    table = build_research_table(processed)
    table.to_csv(processed / "cb_research_comparison_2022.csv", index=False)
    save_comparison_figure(table, PROJECT / "reports/figures")
    print(f"Exported {len(table)} CBs to data/processed/cb_research_comparison_2022.csv")
    print("Saved reports/figures/coverage_outcomes_2022.png and .svg")


if __name__ == "__main__":
    main()
