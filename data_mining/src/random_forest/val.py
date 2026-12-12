import json

from sklearn.metrics import precision_recall_fscore_support
from sklearn.model_selection import ParameterGrid

from data_mining.src.common.load_data import load_splits
from data_mining.src.random_forest.train import ROOT, build_pipeline


def main():
    config = json.loads((ROOT / "config/experiment.json").read_text(encoding="utf-8"))
    splits = load_splits()
    X_train, y_train = splits["train"]
    X_val, y_val = splits["validation"]

    grid = ParameterGrid({
        "model__max_depth": [None, 20],
        "model__min_samples_leaf": [1, 2],
    })

    for drop_columns in ([], config["features_15_drop"]):
        train_features = X_train.drop(columns=drop_columns)
        val_features = X_val.drop(columns=drop_columns)
        print(f"\nRandom Forest | Validation 2016 | {train_features.shape[1]} biến")

        scores = []
        for params in grid:
            pipeline = build_pipeline(train_features, config)
            pipeline.set_params(**params).fit(train_features, y_train)
            predictions = pipeline.predict(val_features)
            precision, recall, f1, _ = precision_recall_fscore_support(
                y_val, predictions, average="binary", pos_label=1, zero_division=0
            )
            scores.append((f1, params))
            print(f"{params} | precision={precision:.4f} | recall={recall:.4f} | F1={f1:.4f}")

        best_f1, best_params = max(scores, key=lambda result: result[0])
        print(f"Tốt nhất theo F1: {best_params} | F1={best_f1:.4f}")


if __name__ == "__main__":
    main()