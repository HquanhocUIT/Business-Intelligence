"""Render comparison evidence from the verified N9 output files."""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import precision_recall_curve, roc_curve

from data_mining.src.integration.compare import OUTPUT, ROOT


EVIDENCE = ROOT / "evidence/ml_integration"
COLORS = {"knn_15": "#2474a4", "knn_16": "#669fc3", "rf_15": "#167860", "rf_16": "#5da48b"}


def save(fig, name):
    fig.savefig(EVIDENCE / name, dpi=154, facecolor="white")
    plt.close(fig)


def main():
    EVIDENCE.mkdir(exist_ok=True)
    summary = pd.read_csv(OUTPUT / "experiments.csv").sort_values("ExperimentID")
    data = pd.read_csv(OUTPUT / "predictions.csv", float_precision="round_trip")
    colors = [COLORS[key] for key in summary.ExperimentID]
    labels = [name.replace(" | ", "\n") for name in summary.Experiment]
    figure, axes = plt.subplots(1, 2, figsize=(11, 4.4), layout="constrained")
    x = np.arange(4)
    for axis, split in zip(axes, ("Validation", "Test")):
        bars = axis.bar(x, summary[f"{split} F1"], color=colors)
        axis.bar_label(bars, fmt="%.3f", padding=4)
        axis.set(title=f"{split} {'2016' if split == 'Validation' else '2017'}",
                 xticks=x, xticklabels=labels, ylim=(0, 1), ylabel="F1 · loss class")
        axis.grid(axis="y", alpha=0.2)
    figure.suptitle("Superstore loss classification · experiment F1")
    save(figure, "N9_02_Feature_Set_Comparison.png")

    figure, axes = plt.subplots(2, 2, figsize=(8.4, 7.4), layout="constrained")
    scale = summary["Test TN"].max()
    for axis, (_, row) in zip(axes.flat, summary.iterrows()):
        values = row[["Test TN", "Test FP", "Test FN", "Test TP"]].to_numpy(dtype=int).reshape(2, 2)
        axis.imshow(values, cmap="Blues", vmin=0, vmax=scale)
        for (i, j), value in np.ndenumerate(values):
            axis.text(j, i, f"{value:,}", ha="center", va="center",
                      color="white" if value > scale / 2 else NAVY, fontsize=14)
        axis.set(title=row["Experiment"], xlabel="Predicted class", ylabel="Actual class",
                 xticks=[0, 1], yticks=[0, 1], xticklabels=["0 Non-loss", "1 Loss"],
                 yticklabels=["0 Non-loss", "1 Loss"])
    figure.suptitle("Test 2017 · 3,312 sales lines per experiment")
    save(figure, "N9_03_Confusion_Matrix_Comparison.png")

    figure, (roc_ax, pr_ax) = plt.subplots(1, 2, figsize=(11, 4.9), layout="constrained")
    for _, row in summary.iterrows():
        experiment = row["ExperimentID"]
        part = data[data.ExperimentID.eq(experiment)]
        y, score = part["ActualIsLoss"], part["LossScore"]
        fpr, tpr, _ = roc_curve(y, score)
        precision, recall, _ = precision_recall_curve(y, score)
        label = row["Experiment"]
        roc_ax.plot(fpr, tpr, color=COLORS[experiment], label=f"{label} · {row['Test ROC AUC']:.3f}")
        pr_ax.step(recall, precision, where="post", color=COLORS[experiment],
                   label=f"{label} · {row['Test Average Precision']:.3f}")
    roc_ax.plot([0, 1], [0, 1], ":", color="#6b7279", label="Chance")
    pr_ax.axhline(data.ActualIsLoss.mean(), linestyle=":", color="#6b7279", label="Loss prevalence")
    roc_ax.set(title="ROC · AUC shown", xlabel="False positive rate", ylabel="True positive rate")
    pr_ax.set(title="Precision–recall · AP shown", xlabel="Recall", ylabel="Precision")
    for axis in (roc_ax, pr_ax):
        axis.set(xlim=(0, 1), ylim=(0, 1.02))
        axis.grid(alpha=0.2)
        axis.legend(fontsize=7, loc="lower left" if axis is pr_ax else "lower right")
    figure.suptitle("Test 2017 · positive class IsLoss = 1 · scores")
    save(figure, "N9_04_ROC_and_Precision_Recall.png")


NAVY = "#142D4E"


if __name__ == "__main__":
    main()
