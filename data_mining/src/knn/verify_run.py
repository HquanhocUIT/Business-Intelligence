"""Reconcile trusted local N8 artifacts with the source, and optionally compare a second run."""

import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from data_mining.src.common.load_data import ROOT, load_splits
from data_mining.src.knn.experiment import (
    CONFIG, SELECTION_ASCENDING, SELECTION_ORDER, THRESHOLD, audit_dataset,
    metrics, score_predictions, sha256,
)


def verify(run):
    metadata = json.loads((run / "run.json").read_text(encoding="utf-8"))
    for name, expected in metadata["input_sha256"].items():
        if sha256(ROOT / name) != expected:
            raise ValueError(f"Run input has changed: {name}")

    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    splits = load_splits()
    source, _ = audit_dataset(config, splits)
    X, actual = splits["test"]
    selection = json.loads((run / "selection.json").read_text(encoding="utf-8"))
    grid = pd.read_csv(run / "validation_grid.csv", float_precision="round_trip")
    best = grid.sort_values(SELECTION_ORDER, ascending=SELECTION_ASCENDING).drop_duplicates("feature_set")
    parameter_columns = ["feature_set", "n_neighbors", "weights", "metric"]
    if (
        len(grid) != metadata["candidate_count"] or grid.duplicated(parameter_columns).any()
        or selection["selected"] != best[parameter_columns].to_dict(orient="records")
        or selection["primary_feature_set"] != best.iloc[0]["feature_set"]
    ):
        raise ValueError("Selection differs from the validation grid")

    summary = pd.read_csv(run / "test_metrics.csv").set_index("feature_set")
    definitions = json.loads((run / "feature_sets.json").read_text(encoding="utf-8"))
    for name, spec in definitions.items():
        data = pd.read_csv(run / f"test_predictions_{name}.csv", float_precision="round_trip")
        probability = data["LossProbability"].to_numpy()
        predicted = data["PredictedIsLoss"].to_numpy()
        np.testing.assert_array_equal(data["RowID"], actual.index)
        np.testing.assert_array_equal(data["ActualIsLoss"], actual)
        np.testing.assert_array_equal(data["OrderID"], source.loc[actual.index, "Order ID"])
        np.testing.assert_array_equal(
            data["OrderDate"], source.loc[actual.index, "Order Date"].dt.strftime("%Y-%m-%d"),
        )
        np.testing.assert_array_equal(data["IsCorrect"], actual.to_numpy() == predicted)
        np.testing.assert_array_equal(predicted, (probability > THRESHOLD).astype(int))
        if (
            not data["RowID"].is_unique or not data["Split"].eq("test").all()
            or not data["Model"].eq("knn").all() or not data["FeatureSet"].eq(name).all()
            or not data["Threshold"].eq(THRESHOLD).all()
            or not np.isfinite(probability).all() or not ((0 <= probability) & (probability <= 1)).all()
        ):
            raise ValueError(f"Invalid predictions in {name}")
        for key, value in metrics(actual, predicted, probability).items():
            np.testing.assert_allclose(value, summary.loc[name, key], rtol=0, atol=1e-14)
        model = joblib.load(run / f"knn_{name}.joblib")
        replay, replay_scores = score_predictions(model, X[spec["columns"]])
        np.testing.assert_array_equal(replay, predicted)
        np.testing.assert_array_equal(replay_scores, probability)
        print(f"PASS {name}: {len(data)} source-aligned predictions, metrics and exact model replay")


def compare(previous, current):
    for filename in ("selection.json", "feature_sets.json", "classification_reports.json",
                     "test_predictions_features_15.csv", "test_predictions_features_16.csv"):
        if (previous / filename).read_bytes() != (current / filename).read_bytes():
            raise ValueError(f"Runs differ in {filename}")
    for filename in ("validation_grid.csv", "validation_selected.csv", "test_metrics.csv"):
        first, second = (pd.read_csv(path / filename, float_precision="round_trip") for path in (previous, current))
        columns = [name for name in first if not name.endswith("_seconds")]
        pd.testing.assert_frame_equal(first[columns], second[columns], check_exact=True)
    print("PASS reproducibility: validation grid, selections, test metrics and exact exports match")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path, help="Trust the origin of local joblib files before loading")
    parser.add_argument("--compare-to", type=Path)
    args = parser.parse_args()
    verify(args.run)
    if args.compare_to:
        compare(args.compare_to, args.run)


if __name__ == "__main__":
    main()
