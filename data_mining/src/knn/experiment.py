"""Run the N8 temporal KNN experiment and export artifacts to a new local run directory."""

import argparse
import hashlib
import json
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
import platform
import subprocess
from time import perf_counter

import joblib
import numpy as np
import pandas as pd
from scipy.sparse import issparse
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.metrics import (
    accuracy_score, average_precision_score, classification_report,
    confusion_matrix, precision_recall_fscore_support, roc_auc_score,
)
from sklearn.model_selection import ParameterGrid
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from data_mining.src.common.load_data import ROOT, load_splits


SOURCE = ROOT / "dataset/raw/Superstore.csv"
CONFIG = ROOT / "config/experiment.json"
RANKING = ROOT / "data_mining/results/feature_selection/20261212T042826_151225Z/ranking.csv"
SOURCE_SHA256 = "58fb59c63089e564d835e4aabe19d371757de1137a5bf1888243ae386c4b7a97"
SPLIT_COUNTS = {"train": (4095, 774), "validation": (2587, 477), "test": (3312, 620)}
THRESHOLD = 0.5
GRID = {
    "n_neighbors": [1, 3, 5, 7, 9, 11, 15, 21, 31, 51],
    "weights": ["uniform", "distance"],
    # Explicit names select the sparse-compatible p=1 and p=2 implementations.
    "metric": ["manhattan", "euclidean"],
}
SELECTION_ORDER = ["f1_loss", "recall_loss", "precision_loss", "n_neighbors",
                   "metric", "weights", "feature_set"]
SELECTION_ASCENDING = [False, False, False, True, True, True, True]


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def audit_dataset(config, splits):
    checksum = sha256(SOURCE)
    if checksum != SOURCE_SHA256:
        raise ValueError(f"Unexpected source SHA-256: {checksum}")
    row_id = config["row_id_column"]
    date_column = config["order_date_column"]
    source = pd.read_csv(
        SOURCE, encoding=config["source_encoding"],
        dtype={row_id: "Int64", "Postal Code": "string",
               "Order ID": "string", "Customer ID": "string"},
    )
    counts = (
        *source.shape, source["Order ID"].nunique(),
        source["Customer ID"].nunique(), int(source["Profit"].lt(0).sum()),
    )
    if counts != (9994, 21, 5009, 793, 1871) or source.isna().any().any():
        raise ValueError(f"Unexpected population or missing source values: {counts}")
    source = source.set_index(row_id, verify_integrity=True)
    source[date_column] = pd.to_datetime(source[date_column], format=config["source_date_format"])

    seen_rows = set()
    seen_orders = set()
    summary = []
    for name, (features, labels) in splits.items():
        rows = source.loc[features.index]
        orders = set(rows["Order ID"])
        date = rows[date_column]
        expected_rows = source.index[source[date_column].dt.year.isin(config["split_years"][name])]
        if (
            (len(rows), int(labels.sum())) != SPLIT_COUNTS[name]
            or set(rows.index) != set(expected_rows)
            or not rows.index.is_unique
            or seen_rows.intersection(rows.index)
            or seen_orders.intersection(orders)
            or not labels.index.equals(rows.index)
            or not np.array_equal(labels, rows["Profit"].lt(0))
        ):
            raise ValueError(f"Unexpected row IDs, order IDs, years or labels in {name}")
        seen_rows.update(rows.index)
        seen_orders.update(orders)
        summary.append({
            "split": name, "rows": len(rows), "loss_rows": int(labels.sum()),
            "orders": len(orders), "start": date.min().date().isoformat(),
            "end": date.max().date().isoformat(),
        })
    if len(seen_rows) != len(source):
        raise ValueError("Split rows do not cover the original population")
    return source, {
        "source_sha256": checksum, "rows": counts[0], "columns": counts[1],
        "orders": counts[2], "customers": counts[3], "loss_rows": counts[4],
        "missing_source_cells": 0, "row_id_overlap": 0, "order_id_overlap": 0,
        "splits": summary,
    }


def feature_sets(config):
    categorical = config["categorical_features"]
    full = config["features_16"]
    reduced = [column for column in full if column not in config["features_15_drop"]]
    return {
        name: {
            "columns": columns,
            "numeric": [column for column in columns if column not in categorical],
            "categorical": [column for column in columns if column in categorical],
            "excluded_from_full": [column for column in full if column not in columns],
        }
        for name, columns in (("features_16", full), ("features_15", reduced))
    }


def build_preprocessor(spec):
    return ColumnTransformer([
        ("numeric", Pipeline([
            ("impute", SimpleImputer(strategy="median")),
            ("scale", StandardScaler()),
        ]), spec["numeric"]),
        ("categorical", Pipeline([
            ("impute", SimpleImputer(missing_values=pd.NA, strategy="most_frequent")),
            ("encode", OneHotEncoder(handle_unknown="ignore", sparse_output=True)),
        ]), spec["categorical"]),
    ], sparse_threshold=1.0)


def build_classifier(params):
    return KNeighborsClassifier(algorithm="brute", n_jobs=1, **params)


def score_predictions(estimator, features):
    classes = np.asarray(estimator.classes_)
    if classes.size != 2 or set(classes) != {0, 1}:
        raise ValueError("Expected binary classes 0 (non-loss) and 1 (loss)")
    loss_index = np.flatnonzero(classes == 1).item()
    probability = estimator.predict_proba(features)[:, loss_index]
    if not np.isfinite(probability).all() or not ((0 <= probability) & (probability <= 1)).all():
        raise ValueError("Invalid loss probabilities")
    # Tied votes remain in class 0, as in sklearn predict for the default class order.
    return (probability > THRESHOLD).astype("int8"), probability


def metrics(actual, predicted, probability):
    precision, recall, f1, _ = precision_recall_fscore_support(
        actual, predicted, average="binary", pos_label=1, zero_division=0,
    )
    tn, fp, fn, tp = confusion_matrix(actual, predicted, labels=[0, 1]).ravel()
    return {
        "accuracy": accuracy_score(actual, predicted), "precision_loss": precision,
        "recall_loss": recall, "f1_loss": f1, "roc_auc": roc_auc_score(actual, probability),
        "average_precision": average_precision_score(actual, probability),
        "specificity": tn / (tn + fp),
        "tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp),
    }


def tune(splits, definitions):
    train, y_train = splits["train"]
    validation, y_validation = splits["validation"]
    results = []
    for name, spec in definitions.items():
        columns = spec["columns"]
        started = perf_counter()
        preprocess = build_preprocessor(spec)
        train_encoded = preprocess.fit_transform(train[columns])
        val_encoded = preprocess.transform(validation[columns])
        preprocess_seconds = perf_counter() - started
        spec["encoded_train"] = train_encoded.shape[1]
        spec["train_matrix"] = "sparse" if issparse(train_encoded) else "dense"
        for params in ParameterGrid(GRID):
            if params["n_neighbors"] > len(train):
                raise ValueError("K exceeds the number of training rows")
            started = perf_counter()
            model = build_classifier(params).fit(train_encoded, y_train)
            fit_seconds = perf_counter() - started
            started = perf_counter()
            predicted, probability = score_predictions(model, val_encoded)
            predict_seconds = perf_counter() - started
            results.append({
                "split": "validation", "feature_set": name, **params,
                "fit_rows": len(train), "validation_rows": len(validation),
                **metrics(y_validation, predicted, probability),
                "shared_preprocess_seconds": preprocess_seconds, "fit_seconds": fit_seconds,
                "predict_seconds": predict_seconds, "candidate_seconds": fit_seconds + predict_seconds,
            })
    return pd.DataFrame(results)


def export_predictions(source, actual, predicted, probability, name):
    rows = source.loc[actual.index]
    if (
        not rows.index.is_unique or not rows.index.equals(actual.index)
        or not rows["Order Date"].dt.year.eq(2017).all()
        or not np.array_equal(actual, rows["Profit"].lt(0))
        or len(predicted) != len(rows) or len(probability) != len(rows)
    ):
        raise ValueError("Test predictions do not match the source population")
    return pd.DataFrame({
        "RowID": rows.index, "OrderID": rows["Order ID"].to_numpy(),
        "OrderDate": rows["Order Date"].dt.strftime("%Y-%m-%d").to_numpy(),
        "Split": "test", "Model": "knn", "FeatureSet": name,
        "ActualIsLoss": actual.to_numpy(), "PredictedIsLoss": predicted,
        "LossProbability": probability, "Threshold": THRESHOLD,
        "IsCorrect": actual.to_numpy() == predicted,
    })


def evaluate(splits, source, definitions, selected, output):
    train, y_train = splits["train"]
    validation, y_validation = splits["validation"]
    test, y_test = splits["test"]
    fit = pd.concat([train, validation])
    y_fit = pd.concat([y_train, y_validation])
    results = []
    reports = {}
    for item in selected.itertuples(index=False):
        name = item.feature_set
        spec = definitions[name]
        columns = spec["columns"]
        params = {"n_neighbors": item.n_neighbors, "weights": item.weights, "metric": item.metric}
        model = Pipeline([
            ("preprocess", build_preprocessor(spec)), ("model", build_classifier(params)),
        ])
        started = perf_counter()
        model.fit(fit[columns], y_fit)
        fit_seconds = perf_counter() - started
        started = perf_counter()
        predicted, probability = score_predictions(model, test[columns])
        predict_seconds = perf_counter() - started
        spec["encoded_refit"] = model.named_steps["model"].n_features_in_
        result = metrics(y_test, predicted, probability)
        if result["tn"] + result["fp"] + result["fn"] + result["tp"] != len(test):
            raise ValueError("Confusion matrix does not cover the test split")
        results.append({
            "split": "test", "model": "knn", "feature_set": name, **params,
            "fit_rows": len(fit), "test_rows": len(test), "test_loss_rows": int(y_test.sum()),
            "threshold": THRESHOLD, **result, "fit_seconds": fit_seconds,
            "predict_seconds": predict_seconds,
        })
        reports[name] = classification_report(
            y_test, predicted, labels=[0, 1], target_names=["non-loss (0)", "loss (1)"],
            output_dict=True, zero_division=0,
        )
        export_predictions(source, y_test, predicted, probability, name).to_csv(
            output / f"test_predictions_{name}.csv", index=False,
        )
        joblib.dump(model, output / f"knn_{name}.joblib", compress=3)

    classes, counts = np.unique(y_fit, return_counts=True)
    majority = classes[counts.argmax()]
    baseline = np.full(len(test), majority)
    results.append({
        "split": "test", "model": "majority", "feature_set": "none", "fit_rows": len(fit),
        "test_rows": len(test), "test_loss_rows": int(y_test.sum()),
        **metrics(y_test, baseline, baseline),
    })
    reports["majority"] = classification_report(
        y_test, baseline, labels=[0, 1], target_names=["non-loss (0)", "loss (1)"],
        output_dict=True, zero_division=0,
    )
    return pd.DataFrame(results), reports


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def run(output_root):
    started = perf_counter()
    git_commit = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True,
    ).strip()
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    splits = load_splits()
    source, audit = audit_dataset(config, splits)
    definitions = feature_sets(config)
    now = datetime.now(timezone.utc)
    output = output_root / now.strftime("%Y%m%dT%H%M%S_%fZ")
    output.mkdir(parents=True, exist_ok=False)
    write_json(output / "dataset_audit.json", audit)

    tuning = tune(splits, definitions)
    selected = (
        tuning.sort_values(SELECTION_ORDER, ascending=SELECTION_ASCENDING)
        .drop_duplicates("feature_set")
    )
    tuning.to_csv(output / "validation_grid.csv", index=False)
    selected.to_csv(output / "validation_selected.csv", index=False)
    # Persist selections before refitting or scoring either test experiment.
    write_json(output / "selection.json", {
        "primary_feature_set": selected.iloc[0]["feature_set"],
        "selection_order": dict(zip(SELECTION_ORDER, [
            "ascending" if ascending else "descending" for ascending in SELECTION_ASCENDING
        ])),
        "selected": selected[["feature_set", *GRID]].to_dict(orient="records"),
        "positive_class": 1, "threshold": THRESHOLD, "comparison": "strictly greater than",
    })

    final, reports = evaluate(splits, source, definitions, selected, output)
    final.to_csv(output / "test_metrics.csv", index=False)
    write_json(output / "classification_reports.json", reports)
    write_json(output / "feature_sets.json", definitions)
    write_json(output / "run.json", {
        "run_id": output.name, "executed_at_utc": now.isoformat(),
        "git_commit_at_start": git_commit,
        "input_sha256": {path.relative_to(ROOT).as_posix(): sha256(path) for path in [
            SOURCE, CONFIG, RANKING, Path(__file__).resolve(),
            ROOT / "data_mining/src/common/load_data.py",
            *(ROOT / f"dataset/splits/{name}_row_ids.csv" for name in splits),
        ]},
        "feature_set_source": CONFIG.relative_to(ROOT).as_posix(),
        "ranking_source": RANKING.relative_to(ROOT).as_posix(),
        "versions": {"python": platform.python_version(), **{
            package: version(package) for package in
            ("numpy", "pandas", "scipy", "scikit-learn", "joblib", "threadpoolctl")
        }},
        "grid": GRID, "candidate_count": len(tuning), "split_years": config["split_years"],
        "train_and_validation_rows": SPLIT_COUNTS["train"][0] + SPLIT_COUNTS["validation"][0],
        "test_previously_observed": config["test_previously_observed"],
        "shared_seed": config["seed"], "knn_random_state": None,
        "algorithm": "brute", "n_jobs": 1, "elapsed_seconds": perf_counter() - started,
        "local_only_files": sorted(path.name for path in output.glob("*.joblib"))
        + sorted(path.name for path in output.glob("test_predictions_*.csv")),
    })
    print(f"Evaluated {len(tuning)} configurations. Primary: {selected.iloc[0]['feature_set']}")
    print(final.to_string(index=False, float_format=lambda value: f"{value:.6f}"))
    print(f"Run: {output}")
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True, type=Path,
                        help="Local artifact parent directory outside the repository")
    args = parser.parse_args()
    output = args.output_dir.resolve()
    if output == ROOT or ROOT in output.parents:
        parser.error("--output-dir must be outside the repository (includes fitted training observations)")
    run(output)


if __name__ == "__main__":
    main()
