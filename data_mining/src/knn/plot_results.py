"""Render N8 evidence from one completed local run (optional matplotlib dependency)."""

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import precision_recall_curve, roc_curve


COLORS = {"features_16": "#226589", "features_15": "#a75328", "none": "#626a73"}
AXIS_METRICS = {
    "accuracy": "Accuracy", "precision_loss": "Precision", "recall_loss": "Recall",
    "f1_loss": "F1", "roc_auc": "ROC-AUC", "average_precision": "AP",
}


def save(fig, output, filename):
    fig.savefig(output / filename, dpi=150, facecolor="white")
    plt.close(fig)


def class_distribution(run, output):
    audit = json.loads((run / "dataset_audit.json").read_text(encoding="utf-8"))
    splits = pd.DataFrame(audit["splits"])
    negative = splits["rows"] - splits["loss_rows"]
    labels = ["Train 2014–2015", "Validation 2016", "Test 2017"]
    fig, ax = plt.subplots(figsize=(8, 4.5), layout="constrained")
    ax.bar(labels, negative, color=COLORS["features_16"], label="Non-loss (0)")
    ax.bar(labels, splits["loss_rows"], bottom=negative,
           color=COLORS["features_15"], label="Loss (1)")
    for x, (total, positive) in enumerate(zip(splits["rows"], splits["loss_rows"])):
        ax.text(x, total + 45, f"{positive:,}/{total:,} loss ({positive / total:.1%})", ha="center")
    ax.set(title="Superstore class distribution by temporal split", ylabel="Sales lines",
           ylim=(0, 4900))
    ax.legend(loc="upper right", ncols=2)
    save(fig, output, "N8_01_Class_Distribution.png")


def validation_grid(run, output):
    grid = pd.read_csv(run / "validation_grid.csv", float_precision="round_trip")
    chosen = pd.read_csv(run / "validation_selected.csv").set_index("feature_set")
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.7), sharey=True, layout="constrained")
    for (name, group), ax in zip(grid.groupby("feature_set", sort=False), axes):
        for (metric, weights), scores in group.groupby(["metric", "weights"]):
            ax.plot(scores["n_neighbors"], scores["f1_loss"], marker="o", markersize=3,
                    linestyle="-" if weights == "distance" else "--",
                    color="#226589" if metric == "euclidean" else "#a75328",
                    label=f"{metric.capitalize()}, {weights}")
        row = chosen.loc[name]
        ax.scatter(row["n_neighbors"], row["f1_loss"], marker="*", s=180, color="#202b38",
                   label="Selected configuration", zorder=4)
        ax.set(title=f"{name} · K={row['n_neighbors']}, {row['metric']}, {row['weights']}",
               xlabel="Number of neighbors (K)", ylabel="F1, loss class (1)")
        ax.grid(alpha=0.2)
    axes[0].legend(fontsize=8)
    fig.suptitle("Validation 2016 · KNN hyperparameter tuning")
    save(fig, output, "N8_02_Validation_Tuning.png")


def confusion_matrices(final, output):
    selected = final[final["model"].eq("knn")]
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.4), layout="constrained")
    max_cell = selected[["tn", "fp", "fn", "tp"]].to_numpy().max()
    for row, ax in zip(selected.itertuples(index=False), axes):
        cells = np.array([[row.tn, row.fp], [row.fn, row.tp]])
        ax.imshow(cells, cmap="Blues", vmin=0, vmax=max_cell)
        for (i, j), value in np.ndenumerate(cells):
            ax.text(j, i, f"{value:,}", ha="center", va="center", fontsize=14,
                    color="white" if value > max_cell / 2 else "#162839")
        ax.set(
            title=f"{row.feature_set} · K={row.n_neighbors:g}, {row.metric}, {row.weights}",
            xlabel="Predicted class", ylabel="Actual class", xticks=[0, 1], yticks=[0, 1],
            xticklabels=["Non-loss (0)", "Loss (1)"], yticklabels=["Non-loss (0)", "Loss (1)"],
        )
    fig.suptitle("Test 2017 · KNN confusion matrices (3,312 sales lines each)")
    save(fig, output, "N8_03_Confusion_Matrices.png")


def score_curves(run, final, output):
    fig, (roc_ax, pr_ax) = plt.subplots(1, 2, figsize=(10.5, 4.6), layout="constrained")
    for row in final[final["model"].eq("knn")].itertuples(index=False):
        data = pd.read_csv(run / f"test_predictions_{row.feature_set}.csv", float_precision="round_trip")
        y, score = data["ActualIsLoss"], data["LossProbability"]
        color = COLORS[row.feature_set]
        fpr, tpr, _ = roc_curve(y, score, pos_label=1)
        precision, recall, _ = precision_recall_curve(y, score, pos_label=1)
        label = f"{row.feature_set}, K={row.n_neighbors:g} ({row.metric}, {row.weights})"
        roc_ax.plot(fpr, tpr, color=color, label=f"{label}\nAUC {row.roc_auc:.3f}")
        pr_ax.step(recall, precision, where="post", color=color,
                   label=f"{label}\nAP {row.average_precision:.3f}")
    roc_ax.plot([0, 1], [0, 1], linestyle=":", color="#626a73", label="Chance")
    pr_ax.axhline(final.iloc[0]["test_loss_rows"] / final.iloc[0]["test_rows"],
                  linestyle=":", color="#626a73", label="Test loss prevalence")
    roc_ax.set(title="ROC curve", xlabel="False positive rate", ylabel="True positive rate")
    pr_ax.set(title="Precision–recall curve", xlabel="Recall", ylabel="Precision")
    for ax in (roc_ax, pr_ax):
        ax.set(xlim=(0, 1), ylim=(0, 1.02))
        ax.grid(alpha=0.2)
    roc_ax.legend(loc="lower right", fontsize=7.5)
    pr_ax.legend(loc="center left", fontsize=7.5)
    fig.suptitle("Test 2017 · score curves for IsLoss = 1")
    save(fig, output, "N8_04_ROC_and_Precision_Recall.png")


def feature_comparison(run, final, output):
    validation = pd.read_csv(run / "validation_selected.csv")
    fig, axes = plt.subplots(2, 1, figsize=(10.5, 7.1), layout="constrained")
    for ax, data, title in (
        (axes[0], validation, "Validation 2016 · selected configurations"),
        (axes[1], final, "Test 2017 · refit configurations and majority baseline"),
    ):
        positions = np.arange(len(AXIS_METRICS))
        for i, row in enumerate(data.to_dict(orient="records")):
            name = row["feature_set"]
            label = ("Majority baseline" if name == "none" else
                     f"{name}, K={row['n_neighbors']:g} ({row['metric']}, {row['weights']})")
            bars = ax.bar(positions + (i - (len(data) - 1) / 2) * 0.22,
                          [row[key] for key in AXIS_METRICS], width=0.22,
                          color=COLORS[name], label=label)
            ax.bar_label(bars, fmt="%.3f", padding=2, fontsize=7)
        ax.set(title=title, xticks=positions, xticklabels=list(AXIS_METRICS.values()),
               ylim=(0, 1.22), ylabel="Score")
        ax.legend(loc="upper center", ncols=len(data), fontsize=7.5)
    fig.suptitle("KNN feature-set performance · positive class IsLoss = 1")
    save(fig, output, "N8_05_Feature_Set_Comparison.png")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    final = pd.read_csv(args.run / "test_metrics.csv")
    class_distribution(args.run, args.output)
    validation_grid(args.run, args.output)
    confusion_matrices(final, args.output)
    score_curves(args.run, final, args.output)
    feature_comparison(args.run, final, args.output)


if __name__ == "__main__":
    main()
