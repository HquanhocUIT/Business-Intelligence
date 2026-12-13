import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import joblib
import numpy as np
import pandas as pd
from scipy.sparse import issparse
from sklearn.pipeline import Pipeline

from data_mining.src.common.load_data import load_splits
from data_mining.src.knn.experiment import (
    CONFIG, GRID, SPLIT_COUNTS, audit_dataset, build_classifier, build_preprocessor,
    export_predictions, feature_sets, metrics, score_predictions,
)


class KNNContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        config = json.loads(CONFIG.read_text(encoding="utf-8"))
        cls.splits = load_splits()
        cls.source, cls.audit = audit_dataset(config, cls.splits)
        cls.specs = feature_sets(config)

    def test_shared_target_and_temporal_populations(self):
        self.assertEqual(self.audit["row_id_overlap"], 0)
        self.assertEqual(self.audit["order_id_overlap"], 0)
        self.assertEqual(self.audit["loss_rows"], 1871)
        for name, (X, y) in self.splits.items():
            self.assertEqual((len(X), int(y.sum())), SPLIT_COUNTS[name])
            np.testing.assert_array_equal(y, self.source.loc[X.index, "Profit"].lt(0))
        self.assertEqual(self.audit["splits"][0]["start"], "2014-01-03")
        self.assertEqual(self.audit["splits"][-1]["end"], "2017-12-30")

    def test_feature_sets_preserve_source_contract(self):
        full, reduced = self.specs["features_16"], self.specs["features_15"]
        self.assertEqual(full["columns"], list(self.splits["train"][0]))
        self.assertEqual(reduced["columns"], [x for x in full["columns"] if x != "Weekday"])
        self.assertEqual(len(full["numeric"]), 7)
        self.assertEqual(len(full["categorical"]), 9)
        self.assertFalse({
            "Profit", "IsLoss", "Profit Margin", "Ship Date", "Row ID", "Order ID",
            "Product ID", "Customer ID", "Customer Name",
        }.intersection(full["columns"]))

    def test_export_preserves_exact_row_identity(self):
        _, actual = self.splits["test"]
        scores = actual.to_numpy(dtype=float)
        predictions = export_predictions(self.source, actual, scores, scores, "features_16")
        self.assertEqual(len(predictions), 3312)
        self.assertTrue(predictions["RowID"].is_unique)
        np.testing.assert_array_equal(predictions["RowID"], actual.index)
        np.testing.assert_array_equal(predictions["OrderID"], self.source.loc[actual.index, "Order ID"])
        self.assertTrue(predictions["OrderDate"].str.startswith("2017-").all())
        self.assertTrue(predictions["IsCorrect"].all())
        with self.assertRaisesRegex(ValueError, "source population"):
            export_predictions(self.source, 1 - actual, scores, scores, "features_16")


class KNNPipelineTests(unittest.TestCase):
    def setUp(self):
        self.train = pd.DataFrame({
            "Sales": [1.0, 3.0, np.nan], "City": pd.Series(["A", "B", pd.NA], dtype="string"),
        })
        self.validation = pd.DataFrame({
            "Sales": [100.0, np.nan], "City": pd.Series(["C", pd.NA], dtype="string"),
        })
        self.spec = {"numeric": ["Sales"], "categorical": ["City"]}

    def test_scaler_and_encoder_learn_only_training_values(self):
        preprocessor = build_preprocessor(self.spec)
        encoded = preprocessor.fit_transform(self.train)
        transformed = preprocessor.transform(self.validation)
        self.assertTrue(issparse(encoded))
        self.assertAlmostEqual(encoded.toarray()[:, 0].mean(), 0)
        self.assertAlmostEqual(encoded.toarray()[:, 0].std(), 1)
        self.assertGreater(transformed[0, 0], 100)
        np.testing.assert_array_equal(transformed.toarray()[:, 1:], [[0, 0], [1, 0]])
        self.assertEqual(transformed[1, 0], 0)

    def test_grid_metric_compatibility_and_reload(self):
        self.assertLessEqual(max(GRID["n_neighbors"]), SPLIT_COUNTS["train"][0])
        for metric in GRID["metric"]:
            with self.subTest(metric=metric), TemporaryDirectory() as temp:
                params = {"n_neighbors": 3, "weights": "distance", "metric": metric}
                estimator = Pipeline([
                    ("preprocess", build_preprocessor(self.spec)),
                    ("model", build_classifier(params)),
                ]).fit(self.train, [0, 1, 0])
                predicted, scores = score_predictions(estimator, self.validation)
                self.assertEqual(predicted.shape, (2,))
                self.assertTrue(((0 <= scores) & (scores <= 1)).all())
                np.testing.assert_array_equal(predicted, estimator.predict(self.validation))
                artifact = Path(temp) / "test.joblib"
                joblib.dump(estimator, artifact)
                reloaded_predicted, reloaded_scores = score_predictions(
                    joblib.load(artifact), self.validation,
                )
                np.testing.assert_array_equal(predicted, reloaded_predicted)
                np.testing.assert_array_equal(scores, reloaded_scores)

    def test_positive_class_mapping_and_metrics(self):
        class ReverseClassOrder:
            classes_ = np.array([1, 0])

            def predict_proba(self, rows):
                return np.array([[0.5, 0.5], [0.8, 0.2], [0.2, 0.8], [0.9, 0.1]])

        actual = [0, 0, 1, 1]
        predicted, scores = score_predictions(ReverseClassOrder(), actual)
        np.testing.assert_array_equal(predicted, [0, 1, 0, 1])
        result = metrics(actual, predicted, scores)
        self.assertEqual([result[key] for key in ("tn", "fp", "fn", "tp")], [1, 1, 1, 1])
        self.assertEqual(result["f1_loss"], 0.5)
        self.assertEqual(result["specificity"], 0.5)
        self.assertEqual(result["roc_auc"], 0.5)
        self.assertAlmostEqual(result["average_precision"], 0.75)
