import hashlib
import json
import platform
import subprocess
from datetime import datetime, timezone

import numpy as np
import pandas as pd
import sklearn
from sklearn.metrics import accuracy_score, confusion_matrix, precision_recall_fscore_support

from data_mining.src.common.load_data import load_splits
from data_mining.src.random_forest.train import ROOT, build_pipeline


def main():
    config = json.loads((ROOT / "config/experiment.json").read_text(encoding="utf-8"))
    splits = load_splits()
    X_train, y_train = splits["train"]
    X_val, y_val = splits["validation"]
    X_test, y_test = splits["test"]

    X_fit = pd.concat([X_train, X_val])
    y_fit = pd.concat([y_train, y_val])
    fixed_params = {"model__max_depth": None, "model__min_samples_leaf": 1}

    results = []
    for drop_columns in ([], config["features_15_drop"]):
        fit_features = X_fit.drop(columns=drop_columns)
        test_features = X_test.drop(columns=drop_columns)
        pipeline = build_pipeline(fit_features, config).set_params(**fixed_params)
        pipeline.fit(fit_features, y_fit)
        predictions = pipeline.predict(test_features)

        precision, recall, f1, _ = precision_recall_fscore_support(
            y_test, predictions, average="binary", pos_label=1, zero_division=0
        )
        tn, fp, fn, tp = confusion_matrix(y_test, predictions, labels=[0, 1]).ravel()
        results.append({
            "features": fit_features.shape[1],
            "accuracy": accuracy_score(y_test, predictions),
            "precision_loss": precision,
            "recall_loss": recall,
            "f1_loss": f1,
            "tn": tn, "fp": fp, "fn": fn, "tp": tp,
        })

    try:
        git_commit = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True, stderr=subprocess.PIPE
        ).strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        git_commit = None

    metadata = {
        "fit_rows": len(X_fit),
        "test_rows": len(X_test),
        "test_loss_rows": int(y_test.sum()),
        "test_previously_observed": config["test_previously_observed"],
        "model_params": pipeline.named_steps["model"].get_params(),
        "source_sha256": hashlib.sha256(
            (ROOT / "dataset/raw/Superstore.csv").read_bytes()
        ).hexdigest(),
        "git_commit": git_commit,
        "versions": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "pandas": pd.__version__,
            "scikit-learn": sklearn.__version__,
        },
    }

    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S_%fZ")
    output = ROOT / "data_mining/results/random_forest" / run_id
    output.mkdir(parents=True)
    summary = pd.DataFrame(results)
    summary.to_csv(output / "metrics.csv", index=False)
    (output / "run.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")

    print(f"Huấn luyện: {len(X_fit)} dòng | Test 2017: {len(X_test)} dòng")
    print(summary.to_string(index=False, float_format=lambda value: f"{value:.4f}"))
    print(f"Kết quả: {output.relative_to(ROOT)}")


if __name__ == "__main__":
    main()