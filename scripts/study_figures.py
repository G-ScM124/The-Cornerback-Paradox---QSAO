"""Visual overview of saved numerical results; no new fits or player rankings.

Export PNG/SVG figures, a multipage PDF, and the numbers actually plotted.
Different outcomes, cohorts and conditioning procedures stay explicitly labeled.
"""

import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.ticker import PercentFormatter
import numpy as np
import pandas as pd

from validate_assignment_rules import PROJECT

COLORS = ["#216D82", "#8A5CA5", "#C37A29", "#71808C"]
BANDS = ["0–<2", "2–<5", "5–<10", "10+"]
FIGURE_DIR = PROJECT/"reports/figures/numerical_study"


class Overview:
    def __init__(self, output):
        self.output = output
        self.sources = set()
        self.records = []
        self.figures = []

    def read(self, relative):
        self.sources.add(relative)
        return pd.read_csv(PROJECT/relative)

    def one(self, frame, source=None, **selectors):
        mask = np.ones(len(frame), bool)
        for key, value in selectors.items():
            mask &= frame[key].eq(value).to_numpy()
        selected = frame.loc[mask]
        if len(selected) != 1:
            raise ValueError(f"Expected one chart result: {selectors}, got {len(selected)}")
        row = selected.iloc[0].to_dict()
        if source:
            row.update(source_file=source, source_row=int(selected.index[0]))
        for a, b in [("credible_lower_95", "credible_upper_95"), ("conditional_lower_95", "conditional_upper_95")]:
            if a in row:
                row.update(lower_95=row[a], upper_95=row[b])
        return row

    def record(self, chart, panel, label, row, scale=1, unit=""):
        self.records.append({"chart": chart, "panel": panel, "label": label,
            "estimate": row["estimate"]*scale, "lower_95": row.get("lower_95", np.nan)*scale,
            "upper_95": row.get("upper_95", np.nan)*scale, "unit": unit,
            "source_file": row["source_file"], "source_row": row["source_row"]})

    def save(self, fig, name, title, note):
        fig.suptitle(title, fontsize=16, fontweight="bold", y=.985, color="#193348")
        fig.text(.015, .018, note, fontsize=9, color="#4F5F6D", va="bottom")
        fig.get_layout_engine().set(rect=(0, .11, 1, .85))
        paths = []
        for extension in ["png", "svg"]:
            path = FIGURE_DIR/f"{name}.{extension}"
            options = {"metadata": {"Date": None}} if extension == "svg" else {}
            fig.savefig(path, dpi=180, **options)
            paths.append(str(path.relative_to(PROJECT)))
        self.pdf.savefig(fig)
        plt.close(fig)
        self.figures.append({"id": name, "title": title, "note": note,
                             "png": paths[0], "svg": paths[1]})

    def forest(self, ax, chart, panel, entries, xlabel, *, zero=True, scale=1, percent=False):
        for y, (label, row, color) in enumerate(entries):
            lo, hi, point = [row[key]*scale for key in ["lower_95", "upper_95", "estimate"]]
            # Lines plus points also allow a point outside a conditional band.
            ax.hlines(y, lo, hi, color=color, lw=2)
            ax.plot([lo, hi], [y, y], "|", color=color, ms=8)
            ax.scatter(point, y, color=color, s=48, zorder=3)
            self.record(chart, panel, label, row, scale, xlabel)
        ax.set(yticks=np.arange(len(entries)), yticklabels=[x[0] for x in entries],
               ylim=(len(entries)-.5, -.5), xlabel=xlabel)
        if zero:
            ax.axvline(0, color="#9EAAB3", lw=1, ls="--", zorder=0)
        if percent:
            ax.xaxis.set_major_formatter(PercentFormatter(100))
        ax.grid(axis="x", alpha=.2)
        ax.set_axisbelow(True)

    def scatter(self):
        source = "data/processed/study_receiver_context_2022/coverage_context_by_CB.csv"
        data = self.read(source)
        original = self.read("data/processed/cb_research_comparison_2022.csv")
        original_ids = set(original.cb_id)
        expanded = data.loc[data.assignments.ge(50)]
        if not original_ids <= set(expanded.cb_id):
            raise ValueError("The expanded cohort no longer contains the original cohort")
        fig, axes = plt.subplots(1, 2, figsize=(11.8, 5.6), sharex=True, sharey=True, layout="constrained")
        for ax, name, part in [(axes[0], "original_94", data.loc[data.cb_id.isin(original_ids)]),
                               (axes[1], "coverage_50", expanded)]:
            for added, label, color in [(False, "Original cohort", COLORS[0]), (True, "Added by coverage threshold", COLORS[1])]:
                group = part.loc[(~part.cb_id.isin(original_ids)).eq(added)]
                if group.empty:
                    continue
                ax.scatter(group.adjusted_mean_separation, group.assigned_INT_rate,
                    s=35, color=color, alpha=.75, linewidths=.5, edgecolors="white", label=label)
                for index, row in group.iterrows():
                    self.records.append({"chart": "coverage_and_INT", "panel": name, "label": str(int(row.cb_id)),
                        "x": row.adjusted_mean_separation, "estimate": row.assigned_INT_rate,
                        "assigned_targets": row.assigned_targets, "assigned_INTs": row.assigned_INTs,
                        "unit": "INTs per 100 assigned targets", "source_file": source, "source_row": int(index)})
            ax.set_title(f"{'Original' if name == 'original_94' else 'Coverage-defined'} cohort: {len(part)} CBs\n"
                         f"{int(part.assigned_targets.sum()):,} targets; {int(part.assigned_INTs.sum())} assigned CB INTs", fontsize=11)
            ax.set_xlabel("Adjusted separation residual (yards)\nLower values mean tighter positioning")
            ax.axvline(0, color="#ABB7BF", lw=1, ls="--")
            ax.grid(alpha=.18)
            ax.set_axisbelow(True)
        axes[0].set_ylabel("Credited CB INTs per 100 assigned targets")
        axes[1].legend(loc="upper right", fontsize=8, frameon=False)
        self.save(fig, "coverage_and_INT", "2022 positioning and interception rates",
            "Each dot is one CB; no players were removed for their results. Rates are conditional on recorded target assignments.\n"
            "The cohorts overlap. This is a descriptive comparison, not a causal effect or a complete coverage grade.")

    def associations(self):
        keys = self.read("data/processed/numerical_study/key_results.csv")
        row = lambda name: self.one(keys, label=name)
        fig, axes = plt.subplots(1, 2, figsize=(13.2, 5.8), layout="constrained")
        self.forest(axes[0], "INT_associations", "2022 tracking", [
            ("Full window: original 94 CBs", row("Original tracking comparison"), COLORS[0]),
            ("Full window: expanded 119 CBs", row("Expanded coverage-defined cohort"), COLORS[1]),
            ("Early positioning → later INTs: 68 CBs", row("Early positioning versus later INT"), COLORS[0]),
            ("Contextual excess INTs: 94 CBs", row("Contextual excess INT association"), COLORS[0]),
        ], "Pearson correlation")
        axes[0].set_title("2022: adjusted separation residual", fontsize=11)
        self.forest(axes[1], "INT_associations", "Later outcome proxies", [
            ("2024 main: 60 CBs", row("2024 outcome-proxy comparison"), COLORS[0]),
            ("2024 early-depth sensitivity", row("2024 early-depth sensitivity"), COLORS[3]),
            ("2025 main: 63 CBs", row("2025 outcome-proxy comparison"), COLORS[1]),
            ("2025 early-depth sensitivity", row("2025 early-depth sensitivity"), COLORS[3]),
        ], "Pearson / partial Pearson correlation")
        axes[1].set_title("2024/2025: early completion percentage allowed", fontsize=11)
        for ax in axes:
            ax.set_xlim(-.5, .4)
        self.save(fig, "INT_associations", "Interception associations and their uncertainty",
            "Dots show estimates; lines show the source analysis's conditional 95% intervals. Zero is marked by the dashed line.\n"
            "Panels use different coverage proxies and periods. Cohorts and sensitivities overlap; no cross-season coefficient is pooled.")

    def validation(self):
        source = "data/processed/cb_route_comparison_uncertainty_2022.csv"
        original = self.read(source)
        keys = self.read("data/processed/numerical_study/key_results.csv")
        fig, axes = plt.subplots(1, 2, figsize=(13.2, 5.5), layout="constrained")
        self.forest(axes[0], "positioning_validation", "Period consistency", [
            ("Targeted-only positioning", self.one(original, source, statistic="Period correlation: targeted-only score"), COLORS[3]),
            ("Broader-assignment positioning", self.one(original, source, statistic="Period correlation: broader-assignment score"), COLORS[0]),
        ], "Early–late Pearson correlation")
        axes[0].set_title("Positioning consistency across periods: 68 CBs", fontsize=11)
        self.forest(axes[1], "positioning_validation", "Later outcomes", [
            ("Later pass-defense rate (expected negative)", self.one(keys, label="Early positioning versus later PD"), COLORS[0]),
            ("Later completion rate (expected positive)", self.one(keys, label="Early positioning versus later completion"), COLORS[1]),
            ("Later INT rate (expected negative)", self.one(keys, label="Early positioning versus later INT"), COLORS[3]),
        ], "Pearson correlation with early positioning")
        axes[1].set_title("Later outcomes: 68 CBs", fontsize=11)
        axes[0].set_xlim(-.15, .6)
        axes[1].set_xlim(-.45, .4)
        self.save(fig, "positioning_validation", "How much support does the positioning measure have?",
            "Lines show conditional 95% intervals. Broader-assignment positioning has higher observed period consistency.\n"
            "PD credit and completion outcomes are incomplete validation measures; consistency does not establish latent coverage ability.")

    def sample_support(self):
        source = "data/processed/study_receiver_context_2022/expanded_cohort_support.csv"
        data = self.read(source)
        chosen = [self.one(data, source, cohort=c) for c in ["original_94", "coverage_50"]]
        fig, axes = plt.subplots(1, 3, figsize=(11.8, 5.2), layout="constrained")
        for ax, metric, title in zip(axes, ["CBs", "assigned_targets", "assigned_INTs"],
                                    ["Cornerbacks", "Assigned targets", "Assigned CB interceptions"]):
            values = [r[metric] for r in chosen]
            ax.bar([0, 1], values, color=COLORS[:2], width=.58)
            for i, (value, row) in enumerate(zip(values, chosen)):
                ax.text(i, value+max(values)*.035, f"{int(value):,}", ha="center", fontsize=13, fontweight="bold")
                self.record("sample_support", metric, row["cohort"], dict(row, estimate=value), unit=title)
            ax.set(xticks=[0, 1], xticklabels=["Original", "Expanded"], title=title, ylim=(0, max(values)*1.24))
            ax.grid(axis="y", alpha=.18)
            ax.set_axisbelow(True)
        self.save(fig, "sample_support", "More CBs add only a few interception events",
            "Both cohorts use 2022 weeks 1–9. The expanded cohort requires at least 50 measured non-INT recorded assignments.\n"
            "Original 94 CBs are retained within the 119-CB cohort. These counts overlap and must not be added together.")

    def target_choice(self):
        source = "data/processed/study_target_choice_2023/target_choice_results.csv"
        data = self.read(source)
        models = [("uniform", "Uniform choice"), ("receiver_context", "Receiver and play context"),
                  ("receiver_context_openness", "Context + measured openness")]
        fig, axes = plt.subplots(1, 2, figsize=(12, 5.3), layout="constrained")
        for ax, metric, xlabel, scale in [(axes[0], "multiclass_log_loss", "Held-out log loss (lower is better)", 1),
                                         (axes[1], "tie_adjusted_top1_accuracy", "Top-choice accuracy (higher is better)", 100)]:
            entries = [(label, self.one(data, source, model=model, statistic=metric), COLORS[i])
                       for i, (model, label) in enumerate(models)]
            self.forest(ax, "target_choice", metric, entries, xlabel, zero=False, scale=scale, percent=scale == 100)
        axes[0].set_xlim(1.4, 1.54)
        axes[1].set_xlim(18, 40)
        self.save(fig, "target_choice", "2023 openness helps predict the selected receiver",
            "Fits use earlier games and evaluation uses later games. Lines show conditional 95% game-weight refit intervals.\n"
            "Openness uses the nearest included defender. This receiver-level result does not identify CB responsibility or a causal avoidance effect.")

    def context_losses(self):
        source = "data/processed/study_completion_2022/model_metrics_paired_model_contrasts.csv"
        data = self.read(source)
        fig, axes = plt.subplots(2, 2, figsize=(12.6, 7.2), layout="constrained")
        for ax, task, title, metric in zip(axes.flat,
                ["INT_all_targets", "completion_non_INT_primary", "yardage_non_INT_primary", "primary_target_choice"],
                ["Credited CB interceptions", "Non-INT completions", "Non-INT target yardage", "Recorded-assignment targeting"],
                ["log_loss", "log_loss", "mean_squared_error", "log_loss"]):
            entries = [(label, self.one(data, source, task=f"{prefix}_{task}", statistic=metric,
                        candidate="context", reference="pooled"), color)
                       for prefix, label, color in [("crossfit", "Cross-fitted", COLORS[0]), ("forward", "Later-game evaluation", COLORS[1])]]
            unit = "MSE" if metric == "mean_squared_error" else "log loss"
            self.forest(ax, "context_losses", task, entries, f"Context minus pooled {unit}")
            ax.set_title(title, fontsize=11)
        self.save(fig, "context_losses", "Does the offensive and situational context model improve predictions?",
            "Left of zero means lower held-out loss than the pooled reference. Lines show conditional 95% paired refit intervals.\n"
            "Panels use different outcomes and loss units. Predictive improvement does not allocate causal credit to a CB or QB.")

    def assignment(self):
        source = "data/processed/assignment_final_validation_2022/final_assignment_metrics.csv"
        data = self.read(source)
        methods = [("Movement choice", "Movement model", COLORS[0]),
                   ("Nearest receiver", "Nearest receiver", COLORS[3]),
                   ("Nearest with distance/margin screen", "Nearest, screened", COLORS[2])]
        fig, axes = plt.subplots(1, 3, figsize=(13.6, 5.8), layout="constrained")
        for ax, metric, title in zip(axes, ["primary_agreement_if_accepted", "retention", "distance_MAE"],
                                    ["Recorded-primary agreement\namong accepted cases", "Share of cases accepted", "Mean absolute distance error\namong accepted cases"]):
            for j, (method, label, color) in enumerate(methods):
                rows = [self.one(data, source, method=method, scheme="All", recorded_distance_band=band, metric=metric) for band in BANDS]
                x = np.arange(len(BANDS))+(j-1)*.035
                scale = 1 if metric == "distance_MAE" else 100
                y, lo, hi = [np.array([r[k]*scale for r in rows]) for k in ["estimate", "lower_95", "upper_95"]]
                ax.plot(x, y, marker="o", color=color, label=label, lw=1.7, ms=4)
                ax.vlines(x, lo, hi, color=color, alpha=.7)
                for band, row in zip(BANDS, rows):
                    self.record("assignment_validation", metric, f"{label}: {band}", row, scale,
                                "yards" if metric == "distance_MAE" else "percent")
            ax.set(title=title, xticks=np.arange(len(BANDS)), xticklabels=BANDS,
                   xlabel="Recorded-primary distance (yards)")
            if metric != "distance_MAE":
                ax.set_ylim(-2, 104)
                ax.yaxis.set_major_formatter(PercentFormatter(100))
            else:
                ax.set_ylim(bottom=0)
                ax.set_ylabel("Yards")
            ax.grid(alpha=.18)
            ax.set_axisbelow(True)
        axes[1].legend(loc="lower left", frameon=False, fontsize=8)
        self.save(fig, "assignment_validation", "Assignment quality deteriorates at large recorded distances",
            "Frozen methods on 5,447 retained cases across 42 reserved games. Intervals condition on the fixed fit and recorded labels.\n"
            "Acceptance and conditional agreement must be read together. Agreement with provider labels is not independently verified responsibility.")

    def build(self):
        FIGURE_DIR.mkdir(parents=True, exist_ok=True)
        pdf = FIGURE_DIR/"study_overview.pdf"
        style = {"font.family": "DejaVu Sans", "font.size": 10,
                 "axes.spines.top": False, "axes.spines.right": False,
                 "axes.labelcolor": "#344B5B", "axes.titlecolor": "#193348",
                 "svg.hashsalt": "cornerback-paradox-study-overview"}
        with plt.rc_context(style), PdfPages(pdf, metadata={"Title": "Cornerback Paradox: numerical study overview",
                                                          "CreationDate": None, "ModDate": None}) as self.pdf:
            for method in [self.scatter, self.associations, self.validation, self.sample_support,
                           self.target_choice, self.context_losses, self.assignment]:
                method()
        plotted = self.output/"chart_data.csv"
        pd.DataFrame(self.records).to_csv(plotted, index=False)
        catalog = self.output/"figure_catalog.json"
        catalog.write_text(json.dumps(self.figures, indent=2)+"\n")
        return {"figures": self.figures, "source_files": sorted(self.sources),
            "artifacts": [p for f in self.figures for p in [f["png"], f["svg"]]]+
                [str(p.relative_to(PROJECT)) for p in [pdf, plotted, catalog]],
            "pdf": str(pdf.relative_to(PROJECT))}


def build(output):
    return Overview(output).build()
