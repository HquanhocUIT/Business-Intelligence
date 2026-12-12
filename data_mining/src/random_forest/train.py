import json
from pathlib import Path

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

from data_mining.src.common.load_data import load_splits


ROOT = Path(__file__).resolve().parents[3]


def build_pipeline(X, config):
    categorical = [column for column in config["categorical_features"] if column in X]
    numeric = [column for column in X if column not in categorical]

    category_pipeline = Pipeline([
        ("fill_missing", SimpleImputer(missing_values=pd.NA, strategy="most_frequent")),
        ("encode", OneHotEncoder(handle_unknown="ignore")),
    ])
    preprocess = ColumnTransformer([
        ("numeric", SimpleImputer(strategy="median"), numeric),
        ("category", category_pipeline, categorical),
    ])
    model = RandomForestClassifier(
        n_estimators=100,
        random_state=config["seed"],
        n_jobs=-1,
    )
    return Pipeline([("preprocess", preprocess), ("model", model)])


def main():
    config = json.loads((ROOT / "config/experiment.json").read_text(encoding="utf-8"))
    splits = load_splits()
    X_train, y_train = splits["train"]
    X_val, y_val = splits["validation"]

    for drop_columns in ([], config["features_15_drop"]):
        train_features = X_train.drop(columns=drop_columns)
        val_features = X_val.drop(columns=drop_columns)

        pipeline = build_pipeline(train_features, config)
        pipeline.fit(train_features, y_train)
        predictions = pipeline.predict(val_features)

        print(f"\nRandom Forest | Validation 2016 | {train_features.shape[1]} biến")
        print(classification_report(
            y_val, predictions, labels=[0, 1], digits=4, zero_division=0
        ))
        print("Confusion matrix (thứ tự lớp [0, 1]):")
        print(confusion_matrix(y_val, predictions, labels=[0, 1]))


if __name__ == "__main__":
    main()