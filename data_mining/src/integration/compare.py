"""Replay N8 and export the frozen N9 experiments and Power BI inputs."""

import argparse
from datetime import datetime, timezone
from importlib.metadata import version
import json
from pathlib import Path
import platform
import subprocess
from time import perf_counter

import numpy as np
import pandas as pd

from data_mining.src.common.load_data import ROOT, load_splits
from data_mining.src.knn.experiment import (
    CONFIG, SOURCE_SHA256, THRESHOLD, audit_dataset, feature_sets, metrics, sha256,
)
from data_mining.src.knn.verify_run import verify as verify_knn
from data_mining.src.random_forest.train import build_pipeline


KNN_RUN = ROOT / "deliverables/knn/20261213T193142_065850Z"
RF_REFERENCE = ROOT / "data_mining/results/random_forest/20261212T061312_795217Z"
OUTPUT = ROOT / "deliverables/ml_integration"
LABELS = {
    "accuracy": "Accuracy", "precision_loss": "Precision", "recall_loss": "Recall",
    "f1_loss": "F1", "roc_auc": "ROC AUC", "average_precision": "Average Precision",
    "specificity": "Specificity", "tn": "TN", "fp": "FP", "fn": "FN", "tp": "TP",
}
OUTCOMES = ("True Negative", "False Positive", "False Negative", "True Positive")


def standardize(rows, actual, model, feature_set):
    aligned = rows.set_index("RowID", verify_integrity=True).sort_index()
    expected = actual.sort_index()
    scores = aligned["LossScore"]
    pred = aligned["PredictedIsLoss"]
    if (
        not np.array_equal(aligned.index, expected.index)
        or not np.array_equal(aligned["ActualIsLoss"], expected)
        or not np.isfinite(scores).all()
        or not scores.between(0, 1).all()
        or not np.array_equal(pred, scores.gt(THRESHOLD).astype(int))
    ):
        raise ValueError(f"Population, labels, scores or threshold mismatch: {model} {feature_set}")
    count = int(feature_set.removeprefix("features_"))
    actual_label = np.where(expected.eq(1), "1 Loss", "0 Non-loss")
    pred_label = np.where(pred.eq(1), "1 Loss", "0 Non-loss")
    outcome = 2 * expected + pred
    return pd.DataFrame({
        "RowID": aligned.index, "ExperimentID": f"{model}_{count}",
        "Model": model, "FeatureSet": feature_set, "DatasetSplit": "test",
        "ActualIsLoss": expected.to_numpy(), "PredictedIsLoss": pred.to_numpy(),
        "LossScore": scores.to_numpy(), "DecisionThreshold": THRESHOLD,
        "ActualClass": actual_label, "PredictedClass": pred_label,
        "Outcome": np.asarray(OUTCOMES)[outcome.to_numpy()],
        "IsCorrect": expected.eq(pred).astype(int).to_numpy(),
        **{name.replace(" ", "") + "Flag": outcome.eq(i).astype(int).to_numpy()
           for i, name in enumerate(OUTCOMES)},
    })


def fit_rf(train, target, evaluation, actual, columns, config, params):
    model = build_pipeline(train[columns], config)
    model.set_params(**params)
    start = perf_counter()
    model.fit(train[columns], target)
    fit_time = perf_counter() - start
    start = perf_counter()
    scores = model.predict_proba(evaluation[columns])[:, list(model.classes_).index(1)]
    predicted = model.predict(evaluation[columns])
    predict_time = perf_counter() - start
    scores_frame = pd.DataFrame({
        "RowID": evaluation.index, "ActualIsLoss": actual.to_numpy(),
        "PredictedIsLoss": predicted, "LossScore": scores,
    })
    np.testing.assert_array_equal(predicted, scores > THRESHOLD)
    encoded = len(model.named_steps["preprocess"].get_feature_names_out())
    return model, scores_frame, fit_time, predict_time, encoded


def report_metrics(rows):
    return metrics(rows["ActualIsLoss"], rows["PredictedIsLoss"], rows["LossScore"])


def paired_errors(knn, rf, feature_set):
    both = knn.merge(rf, on=["RowID", "ActualIsLoss"], validate="one_to_one",
                     suffixes=("_knn", "_rf"))
    if len(both) != len(knn) or len(both) != len(rf):
        raise ValueError("Paired predictions have different sales lines")
    correct_knn = both["IsCorrect_knn"].eq(1)
    correct_rf = both["IsCorrect_rf"].eq(1)
    loss = both[both["ActualIsLoss"].eq(1)]
    found_knn = loss["PredictedIsLoss_knn"].eq(1)
    found_rf = loss["PredictedIsLoss_rf"].eq(1)
    return {
        "FeatureSet": feature_set, "BothCorrect": int((correct_knn & correct_rf).sum()),
        "BothIncorrect": int((~correct_knn & ~correct_rf).sum()),
        "OnlyKNNCorrect": int((correct_knn & ~correct_rf).sum()),
        "OnlyRFCorrect": int((~correct_knn & correct_rf).sum()),
        "BothDetectLoss": int((found_knn & found_rf).sum()),
        "OnlyKNNDetectsLoss": int((found_knn & ~found_rf).sum()),
        "OnlyRFDetectsLoss": int((~found_knn & found_rf).sum()),
        "BothMissLoss": int((~found_knn & ~found_rf).sum()),
    }


def compare(knn_run, output):
    start = perf_counter()
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    splits = load_splits()
    audit_dataset(config, splits)
    verify_knn(knn_run)
    definitions = feature_sets(config)
    train, y_train = splits["train"]
    val, y_val = splits["validation"]
    test, y_test = splits["test"]
    fit, y_fit = pd.concat([train, val]), pd.concat([y_train, y_val])
    rf_reference = pd.read_csv(RF_REFERENCE / "metrics.csv").set_index("features")
    rf_run = json.loads((RF_REFERENCE / "run.json").read_text(encoding="utf-8"))
    if rf_run["source_sha256"] != SOURCE_SHA256 or rf_run["model_params"]["random_state"] != config["seed"]:
        raise ValueError("RF reference dataset or seed changed")
    rf_params = {"model__" + key: rf_run["model_params"][key]
                 for key in ("n_estimators", "max_depth", "min_samples_leaf")}
    knn_validation = pd.read_csv(knn_run / "validation_selected.csv").set_index("feature_set")
    knn_test = pd.read_csv(knn_run / "test_metrics.csv").set_index("feature_set")
    knn_defs = json.loads((knn_run / "feature_sets.json").read_text(encoding="utf-8"))
    if any(knn_defs[name]["columns"] != spec["columns"] for name, spec in definitions.items()):
        raise ValueError("N8 and current feature contracts differ")
    output.mkdir(parents=True, exist_ok=True)
    predictions, summaries, pairs, alignment = [], [], [], []
    for name, spec in definitions.items():
        count = len(spec["columns"])
        column_list = spec["columns"]
        k_valid = knn_validation.loc[name]
        k_test = knn_test.loc[name]
        knn_raw = pd.read_csv(knn_run / f"test_predictions_{name}.csv", float_precision="round_trip")
        knn = standardize(knn_raw.rename(columns={"LossProbability": "LossScore"}), y_test, "knn", name)
        _, validation, _, _, _ = fit_rf(train, y_train, val, y_val, column_list, config, rf_params)
        _, rf_raw, rf_fit, rf_predict, rf_dim = fit_rf(
            fit, y_fit, test, y_test, column_list, config, rf_params,
        )
        rf = standardize(rf_raw, y_test, "rf", name)
        rf_test = report_metrics(rf)
        for key, expected in rf_reference.loc[count].items():
            np.testing.assert_allclose(rf_test[key], expected, atol=1e-14, rtol=0)
        rf.to_csv(output / f"rf_test_predictions_{name}.csv", index=False)
        for key, rows, valid, final, fit_time, predict_time, encoded, size, model_config in (
            ("knn", knn, k_valid, report_metrics(knn), k_test["fit_seconds"],
             k_test["predict_seconds"], knn_defs[name]["encoded_refit"],
             (knn_run / f"knn_{name}.joblib").stat().st_size,
             f"K={int(k_valid['n_neighbors'])}, {k_valid['metric']}, {k_valid['weights']}"),
            ("rf", rf, report_metrics(validation), rf_test, rf_fit, rf_predict, rf_dim, None,
             "100 trees, seed 42, depth unrestricted, min leaf 1"),
        ):
            experiment = f"{key}_{count}"
            model_name = "KNN" if key == "knn" else "Random Forest"
            summaries.append({
                "ExperimentID": experiment, "Model": model_name,
                "Feature Count": count, "Experiment": f"{model_name} | {count} features",
                "Configuration": model_config, "Test Rows": len(rows), "Actual Losses": int(y_test.sum()),
                **{f"Validation {label}": valid[field] for field, label in LABELS.items()},
                **{f"Test {label}": final[field] for field, label in LABELS.items()},
                "Encoded Dimension": encoded, "Fit Seconds": fit_time,
                "Predict Seconds": predict_time, "Artifact Bytes": size,
            })
            alignment.append({"ExperimentID": experiment, "Rows": len(rows), "Unique RowIDs": rows.RowID.nunique(),
                              "Actual Losses": int(rows.ActualIsLoss.sum()), "Status": "PASS"})
            predictions.append(rows)
        pairs.append(paired_errors(knn, rf, name))

    long = pd.concat(predictions, ignore_index=True)
    if long.duplicated(["ExperimentID", "RowID"]).any() or len(long) != 4 * len(y_test):
        raise ValueError("Duplicate or missing experiment predictions")
    if not long[[name.replace(" ", "") + "Flag" for name in OUTCOMES]].sum(axis=1).eq(1).all():
        raise ValueError("Confusion flags must partition prediction rows")
    summary = pd.DataFrame(summaries)
    order = summary.sort_values(
        ["Validation F1", "Validation Recall", "Validation Precision", "ExperimentID"],
        ascending=[False, False, False, True],
    )
    preferred = order.iloc[0]["ExperimentID"]
    summary["Selection"] = np.where(summary["ExperimentID"].eq(preferred), "Validation selected", "Compared")
    summary["Observed Test Rank"] = summary["Test F1"].rank(ascending=False, method="min").astype(int)
    summary.to_csv(output / "experiments.csv", index=False)
    long.to_csv(output / "predictions.csv", index=False)
    pd.DataFrame(pairs).to_csv(output / "paired_errors.csv", index=False)
    pd.DataFrame(alignment).to_csv(output / "alignment.csv", index=False)
    majority = np.zeros(len(y_test), dtype=int)
    manifest = {
        "created_utc": datetime.now(timezone.utc).isoformat(), "source_sha256": SOURCE_SHA256,
        "git_revision": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "python": platform.python_version(),
        "library_versions": {pkg: version(pkg)
                             for pkg in ("pandas", "numpy", "scikit-learn", "joblib")},
        "knn_run": knn_run.name, "rf_reference": RF_REFERENCE.name,
        "split_years": config["split_years"], "feature_sets": definitions,
        "threshold": {"rule": "score > 0.5; ties go to 0", "calibrated": False},
        "preferred": preferred, "selection": "Validation F1, Recall, Precision descending; then experiment ID",
        "files": {path.name: sha256(path) for path in sorted(output.glob("*.csv"))},
        "majority_baseline": metrics(y_test, majority, majority), "elapsed_seconds": perf_counter() - start,
    }
    (output / "comparison_run.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(summary[["ExperimentID", "Validation F1", "Test F1", "Test ROC AUC", "Test Average Precision"]]
          .to_string(index=False))
    print(f"PASS {len(long)} predictions; validation selection: {preferred}")
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--knn-run", type=Path, default=KNN_RUN)
    args = parser.parse_args()
    compare(args.knn_run, OUTPUT)


if __name__ == "__main__":
    main()
