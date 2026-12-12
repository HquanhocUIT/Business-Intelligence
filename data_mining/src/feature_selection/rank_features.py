import hashlib
import json
import platform
import subprocess
from datetime import datetime, timezone

import numpy as np
import pandas as pd
import sklearn
from sklearn.inspection import permutation_importance
from sklearn.metrics import f1_score, make_scorer

from data_mining.src.common.load_data import load_splits
from data_mining.src.random_forest.train import ROOT, build_pipeline


def main():
    config = json.loads((ROOT / "config/experiment.json").read_text(encoding="utf-8"))
    splits = load_splits()
    X_train, y_train = splits["train"]
    X_val, y_val = splits["validation"]

    pipeline = build_pipeline(X_train, config).fit(X_train, y_train)
    scorer = make_scorer(f1_score, pos_label=1, zero_division=0)
    baseline_f1 = scorer(pipeline, X_val, y_val)
    repeats = 5
    result = permutation_importance(
        pipeline, X_val, y_val,
        scoring=scorer, n_repeats=repeats, random_state=config["seed"],
    )
    ranking = pd.DataFrame({
        "feature": X_val.columns,
        "mean_f1_drop": result.importances_mean,
        "std_f1_drop": result.importances_std,
    }).sort_values("mean_f1_drop", ascending=False, kind="stable")

    source = ROOT / "dataset/raw/Superstore.csv"

    try:
      git_commit = subprocess.check_output(
          ["git", "rev-parse", "HEAD"],
          cwd=ROOT,
          text=True,
          stderr=subprocess.PIPE,
      ).strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
      git_commit = None
      print("Không lấy được mã commit Git. Vẫn lưu kết quả xếp hạng.")
    
    metadata = {
        "validation_year": 2016,
        "validation_f1_loss": baseline_f1,
        "n_repeats": repeats,
        "seed": config["seed"],
        "model_params": pipeline.named_steps["model"].get_params(),
        "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "git_commit": git_commit,
        "versions": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "pandas": pd.__version__,
            "scikit-learn": sklearn.__version__,
        },
    }

    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S_%fZ")
    output = ROOT / "data_mining/results/feature_selection" / run_id
    output.mkdir(parents=True)
    ranking.to_csv(output / "ranking.csv", index=False)
    (output / "run.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")

    print(f"F1 lớp lỗ trước khi xáo: {baseline_f1:.4f}")
    print(ranking.to_string(index=False, float_format=lambda value: f"{value:.6f}"))
    print(f"Kết quả: {output.relative_to(ROOT)}")


if __name__ == "__main__":
    main()