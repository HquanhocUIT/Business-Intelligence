"""Render five Superstore Random Forest figures from the saved N9 results.

Run from the repository root with:
    python -m data_mining.src.random_forest.plot_results
Use --help to select a different results folder, ranking CSV, or output folder.
By default, inputs are discovered in deliverables/ml_integration or
evidence/ml_integration, relative to this repository.
"""

import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score, average_precision_score, confusion_matrix, f1_score,
    precision_recall_curve, precision_score, recall_score, roc_auc_score, roc_curve,
)

ROOT = Path(__file__).resolve().parents[3]
ML_FOLDERS = (ROOT / "deliverables/ml_integration", ROOT / "evidence/ml_integration")
DEFAULT_OUTPUT = ROOT / "evidence/random_forest"
DEFAULT_RANKING = ROOT / (
    "data_mining/results/feature_selection/20261212T042826_151225Z/ranking.csv"
)
FEATURES = {
    "Sales", "Quantity", "Discount", "Category", "Sub-Category", "Product Name",
    "Segment", "Ship Mode", "City", "State", "Postal Code", "Region", "Year",
    "Quarter", "Month", "Weekday",
}
MODEL_NAMES = {"rf_15": "RF 15", "rf_16": "RF 16"}
COLORS = {"rf_15": "#00796C", "rf_16": "#285EAA"}
INK, MUTED, GRID = "#192A41", "#4D5D70", "#DCE5EF"
GOLD = "#965B0F"
METRICS = {
    "Accuracy": accuracy_score,
    "Precision": precision_score,
    "Recall": recall_score,
    "F1": f1_score,
    "ROC AUC": roc_auc_score,
    "Average Precision": average_precision_score,
}
SCORE_METRICS = {"ROC AUC", "Average Precision"}
OUTCOMES = ("TN", "FP", "FN", "TP")
LABELS = ["Non-loss", "Loss"]
TEST_NOTE = "2017 test set  ·  3,312 sales lines  ·  620 actual losses"
THRESHOLD_NOTE = "A line is flagged when its loss score exceeds 0.50."
SOURCE_NOTE = "Source   Superstore project prediction replay, verified against N9."
plt.rcParams.update({
    "font.family": "DejaVu Sans", "text.color": INK, "axes.labelcolor": INK,
    "axes.edgecolor": GRID, "xtick.color": MUTED, "ytick.color": MUTED,
    "xtick.labelsize": 10, "ytick.labelsize": 10, "axes.labelsize": 11,
    "axes.spines.top": False, "axes.spines.right": False,
    "figure.facecolor": "white", "savefig.facecolor": "white",
    "pdf.fonttype": 42,
})


def load_verified(ml_dir, ranking_path):
    expected = pd.read_csv(ml_dir / "experiments.csv").set_index("ExperimentID", verify_integrity=True)
    rows = pd.read_csv(ml_dir / "predictions.csv", float_precision="round_trip")
    chart_rows, matrices, stats = {}, {}, {}
    for name in MODEL_NAMES:
        data = rows[rows["ExperimentID"].eq(name)].set_index("RowID", verify_integrity=True).sort_index()
        actual, predicted, score = data["ActualIsLoss"], data["PredictedIsLoss"], data["LossScore"]
        assert len(data) == 3312 and actual.sum() == 620 and data["DatasetSplit"].eq("test").all()
        assert score.between(0, 1).all()
        np.testing.assert_array_equal(predicted, score.gt(.50))
        matrix = confusion_matrix(actual, predicted, labels=[0, 1])
        values = {metric: fn(actual, score if metric in SCORE_METRICS else predicted)
                  for metric, fn in METRICS.items()}
        values.update(dict(zip(OUTCOMES, matrix.ravel().tolist())))
        for metric, value in values.items():
            np.testing.assert_allclose(value, expected.loc[name, "Test " + metric], atol=1e-12, rtol=0)
        chart_rows[name], matrices[name], stats[name] = data, matrix, values
    pd.testing.assert_series_equal(chart_rows["rf_15"]["ActualIsLoss"], chart_rows["rf_16"]["ActualIsLoss"])

    ranking = pd.read_csv(ranking_path).sort_values("mean_f1_drop", ascending=False, kind="stable")
    if not ranking["feature"].is_unique or set(ranking["feature"]) != FEATURES:
        raise ValueError(f"{ranking_path} must contain all 16 original Superstore features.")
    return chart_rows, matrices, stats, ranking


def frame(title, context, footer, height=6.2):
    fig = plt.figure(figsize=(11.5, height))
    fig.text(.055, .951, title, fontsize=25, fontweight="bold", va="top")
    fig.text(.056, .873, context, fontsize=11.4, color=MUTED, va="top")
    fig.add_artist(plt.Line2D([.055, .945], [.823, .823], transform=fig.transFigure,
                              color=GRID, linewidth=1))
    fig.add_artist(plt.Line2D([.055, .945], [.084, .084], transform=fig.transFigure,
                              color=GRID, linewidth=1))
    fig.text(.056, .048, footer, fontsize=9, color=MUTED, va="center")
    return fig


def grid(ax, axis="both"):
    ax.set_axisbelow(True)
    ax.grid(axis=axis, color=GRID, linewidth=.75)
    ax.tick_params(length=0, pad=6)


def legend(ax, **kwargs):
    return ax.legend(frameon=True, facecolor="white", edgecolor=GRID,
                     fontsize=10, labelcolor=INK, borderpad=.8, **kwargs)


def matrices_figure(matrices):
    fig = frame("Confusion matrices", TEST_NOTE, THRESHOLD_NOTE + "   " + SOURCE_NOTE)
    cmap = mcolors.LinearSegmentedColormap.from_list("matrix", ["#EAF2FA", "#A2C3E9", "#205596"])
    for j, (model, values) in enumerate(matrices.items()):
        ax = fig.add_axes([.165 + j * .43, .239, .242, .485])
        ax.imshow(values, vmin=0, vmax=2692, cmap=cmap)
        ax.set_title(MODEL_NAMES[model], pad=12, fontsize=15, color=COLORS[model], fontweight="bold")
        ax.set(xticks=[0, 1], xticklabels=LABELS, yticks=[0, 1], yticklabels=LABELS,
               xlabel="Predicted class")
        if j == 0:
            ax.set_ylabel("Actual class")
        ax.tick_params(length=0, pad=8)
        for spine in ax.spines.values():
            spine.set_visible(False)
        ax.axhline(.5, color="white", linewidth=3)
        ax.axvline(.5, color="white", linewidth=3)
        for index, (value, tag) in enumerate(zip(values.ravel(), OUTCOMES)):
            row, col = divmod(index, 2)
            color = "white" if value > 2000 else INK
            ax.text(col, row - .08, f"{value:,}", ha="center", va="center",
                    color=color, fontweight="bold", fontsize=23)
            ax.text(col, row + .20, tag, ha="center", va="center", color=color, fontsize=10)
        ax.text(.5, -.235, f"{values[1, 1]} detected   •   {values[1, 0]} missed",
                ha="center", va="top", transform=ax.transAxes, color=MUTED, fontsize=10)
    return fig


def curves_figure(rows, stats, pr=False):
    title = "Precision–recall curve" if pr else "Receiver operating characteristic"
    fig = frame(title, TEST_NOTE, "Markers show the operating point at a loss score > 0.50.   " + SOURCE_NOTE)
    ax = fig.add_axes([.105, .21, .82, .565])
    for index, (name, data) in enumerate(rows.items()):
        actual, score = data["ActualIsLoss"], data["LossScore"]
        values = stats[name]
        if pr:
            precision, recall, _ = precision_recall_curve(actual, score)
            line = ax.step(recall[::-1], precision[::-1], where="pre", color=COLORS[name],
                           lw=2.5, linestyle="--" if index else "-",
                           label=f"{MODEL_NAMES[name]}   |   AP {values['Average Precision']:.2%}")[0]
            mark_x, mark_y = values["Recall"], values["Precision"]
        else:
            fpr, tpr, _ = roc_curve(actual, score, drop_intermediate=False)
            line = ax.plot(fpr, tpr, color=COLORS[name], lw=2.5,
                           linestyle="--" if index else "-",
                           label=f"{MODEL_NAMES[name]}   |   ROC-AUC {values['ROC AUC']:.2%}")[0]
            mark_x = values["FP"] / (values["TN"] + values["FP"])
            mark_y = values["Recall"]
        ax.scatter(mark_x, mark_y, c=line.get_color(), edgecolors="white", linewidths=.8,
                   s=64, zorder=5, marker="D" if index else "o", clip_on=False)
    if pr:
        prevalence = rows["rf_15"]["ActualIsLoss"].mean()
        ax.axhline(prevalence, color="#8794A7", linewidth=1.3, linestyle=":",
                    label=f"Loss prevalence   |   {prevalence:.2%}")
    else:
        ax.plot([0, 1], [0, 1], color="#8794A7", linewidth=1.3, linestyle=":",
                label="No-discrimination baseline")
    ax.set(xlim=(0, 1), ylim=(0, 1.02),
           xlabel="Recall (loss class)" if pr else "False positive rate",
           ylabel="Precision (loss class)" if pr else "True positive rate")
    ax.set_xticks(np.linspace(0, 1, 6), labels=[f"{n}%" for n in range(0, 101, 20)])
    ax.set_yticks(np.linspace(0, 1, 6), labels=[f"{n}%" for n in range(0, 101, 20)])
    grid(ax)
    legend(ax, loc="lower left" if pr else "lower right")
    return fig


def importance_figure(ranking):
    fig = frame("Permutation feature importance",
                "RF 16  ·  Validation 2016  ·  Loss-class F1 before shuffling 84.30%",
                "Bars show mean F1 decrease. Whiskers show ±1 standard deviation across 5 shuffles. Seed 42.",
                height=8.1)
    ax = fig.add_axes([.205, .725, .635, .05])
    top = ranking.iloc[0]
    ax.barh([0], [100 * top["mean_f1_drop"]], xerr=[100 * top["std_f1_drop"]], height=.52,
            color=COLORS["rf_16"], error_kw={"ecolor": INK, "capsize": 3, "elinewidth": 1})
    ax.set(xlim=(0, 60), ylim=(-.7, .7), yticks=[0], yticklabels=[top["feature"]],
           xticks=np.arange(0, 61, 10))
    grid(ax, "x")
    ax.spines["left"].set_visible(False)
    ax.text(1.04, 0, f"{100*top['mean_f1_drop']:.3f}", transform=ax.get_yaxis_transform(),
            va="center", fontsize=10, fontweight="bold")

    fig.text(.205, .651, "Remaining 15 features on an expanded scale", fontsize=10.5,
             fontweight="bold", color=MUTED)
    fig.text(.86, .651, "Mean ΔF1", fontsize=9.4, fontweight="bold", color=MUTED)
    ax = fig.add_axes([.205, .178, .635, .454])
    rest = ranking.iloc[1:]
    y = np.arange(len(rest))
    values = rest["mean_f1_drop"].to_numpy() * 100
    deviations = rest["std_f1_drop"].to_numpy() * 100
    colors = [GOLD if n == "Weekday" else ("#8794A7" if v < 0 else "#5886BF")
              for v, n in zip(values, rest["feature"])]
    ax.barh(y, values, xerr=deviations, height=.60, color=colors,
            error_kw={"ecolor": INK, "capsize": 2.4, "elinewidth": .9})
    ax.axvline(0, color=MUTED, linewidth=.85)
    ax.set(xlim=(-.55, 6.8), ylim=(len(y)-.43, -.58),
           yticks=y, yticklabels=list(rest["feature"]), xticks=np.arange(0, 7),
           xlabel="Decrease in validation F1 (percentage points)")
    ax.spines["left"].set_visible(False)
    grid(ax, "x")
    for idx, (n, v) in enumerate(zip(rest["feature"], values)):
        ax.text(1.04, idx, f"{v:.3f}", transform=ax.get_yaxis_transform(),
                va="center", fontsize=9, color=GOLD if n == "Weekday" else MUTED,
                fontweight="bold" if n == "Weekday" else "normal")
    weekday_label = next(t for t in ax.get_yticklabels() if t.get_text() == "Weekday")
    weekday_label.set_color(GOLD)
    weekday_label.set_fontweight("bold")
    return fig


def performance_figure(stats):
    fig = frame("RF 15 vs RF 16 performance", TEST_NOTE,
                "Precision, recall and F1 refer to the loss class.   " + SOURCE_NOTE)
    ax = fig.add_axes([.085, .217, .861, .51])
    categories = ["Accuracy", "Precision", "Recall", "F1", "ROC-AUC", "Average\nprecision"]
    xpos = np.arange(len(categories))
    for j, (name, values) in enumerate(stats.items()):
        heights = [values[m] for m in METRICS]
        bars = ax.bar(xpos + (j-.5)*.39, heights, .29, color=COLORS[name], label=MODEL_NAMES[name])
        ax.bar_label(bars, labels=[f"{val:.2%}" for val in heights],
                     padding=4.5, fontsize=8.8, color=COLORS[name], fontweight="bold")
    ax.set(xlim=(-.54, 5.54), ylim=(0, 1.083), xticks=xpos, xticklabels=categories,
           yticks=np.linspace(0, 1, 6))
    ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    ax.tick_params(axis="x", labelsize=10.7)
    grid(ax, "y")
    legend(ax, loc="upper right", bbox_to_anchor=(1, 1.17), ncols=2)
    return fig


def main():
    parser = argparse.ArgumentParser(description="Render the five Superstore Random Forest charts.")
    parser.add_argument("--ml-dir", type=Path,
                        help="folder containing predictions.csv and experiments.csv; "
                             "default: discover in deliverables/ml_integration, then evidence/ml_integration")
    parser.add_argument("--ranking", type=Path, default=DEFAULT_RANKING,
                        help="ranking.csv from the 2016 validation run")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="PNG output directory")
    args = parser.parse_args()
    if args.ml_dir is None:
        args.ml_dir = next(
            (folder for folder in ML_FOLDERS
             if all((folder / name).is_file() for name in ("experiments.csv", "predictions.csv"))),
            ML_FOLDERS[0],
        )
    for path in (args.ml_dir / "experiments.csv", args.ml_dir / "predictions.csv", args.ranking):
        if not path.is_file():
            parser.error(f"Missing {path}. Put both N9 CSVs in evidence/ml_integration "
                         "or deliverables/ml_integration, or pass --ml-dir / --ranking explicitly.")
    rows, matrices, stats, ranking = load_verified(args.ml_dir, args.ranking)
    print(f"Verified inputs: {args.ml_dir}")
    args.output.mkdir(parents=True, exist_ok=True)
    figures = [
        ("01_RF_Confusion_Matrices", matrices_figure(matrices)),
        ("02_RF_ROC_Curve", curves_figure(rows, stats)),
        ("03_RF_Precision_Recall_Curve", curves_figure(rows, stats, pr=True)),
        ("04_RF_Permutation_Feature_Importance", importance_figure(ranking)),
        ("05_RF_15_vs_RF_16_Performance", performance_figure(stats)),
    ]
    for filename, fig in figures:
        path = args.output / f"{filename}.png"
        fig.savefig(path, dpi=240)
        plt.close(fig)
        print(path)
    print("Verified six test metrics and all four confusion counts for both RF models against experiments.csv.")


if __name__ == "__main__":
    main()
