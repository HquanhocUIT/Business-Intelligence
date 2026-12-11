"""Synthetic smoke tests of the shared ML runtime, not Superstore accuracy claims."""

import unittest

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.metrics import f1_score
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


class MLRuntimeTests(unittest.TestCase):
    def test_shared_runtime_fits_models_and_handles_unseen_categories(self):
        train = pd.DataFrame({"Sales": [10, 20, 30, 40, 50, 60],
                              "Segment": ["A", "B", "A", "B", "A", "B"]})
        labels = np.array([0, 1, 0, 1, 0, 1])
        validation = pd.DataFrame({"Sales": [15, 35], "Segment": ["A", "unseen"]})
        actual = np.array([0, 1])
        for model in [DummyClassifier(strategy="most_frequent"),
                      KNeighborsClassifier(n_neighbors=3),
                      RandomForestClassifier(n_estimators=10, random_state=42, n_jobs=1)]:
            with self.subTest(model=type(model).__name__):
                transformer = ColumnTransformer([
                    ("numeric", StandardScaler(), ["Sales"]),
                    ("category", OneHotEncoder(handle_unknown="ignore"), ["Segment"]),
                ])
                pipeline = Pipeline([("preprocess", transformer), ("model", model)])
                pipeline.fit(train, labels)
                predicted = pipeline.predict(validation)
                self.assertEqual(predicted.shape, (2,))
                self.assertTrue(set(predicted).issubset({0, 1}))
                self.assertTrue(np.isfinite(f1_score(actual, predicted, zero_division=0)))
                importance = permutation_importance(
                    pipeline, validation, actual, scoring="f1", n_repeats=2, random_state=42)
                self.assertEqual(importance.importances_mean.shape, (2,))
                self.assertTrue(np.isfinite(importance.importances_mean).all())
