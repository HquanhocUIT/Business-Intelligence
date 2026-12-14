import unittest

import numpy as np
import pandas as pd

from data_mining.src.integration.compare import fit_rf, paired_errors, report_metrics, standardize


class PredictionContractTests(unittest.TestCase):
    def setUp(self):
        self.actual = pd.Series([0, 1, 1, 0], index=[10, 20, 30, 40])
        self.raw = pd.DataFrame({
            "RowID": [40, 20, 10, 30], "ActualIsLoss": [0, 1, 0, 1],
            "LossScore": [0.9, 0.8, 0.2, 0.5], "PredictedIsLoss": [1, 1, 0, 0],
        })

    def test_row_id_alignment_threshold_tie_and_flags(self):
        result = standardize(self.raw, self.actual, "rf", "features_15")
        self.assertEqual(result.RowID.tolist(), [10, 20, 30, 40])
        self.assertEqual(result.ExperimentID.unique().tolist(), ["rf_15"])
        self.assertEqual(result.PredictedIsLoss.tolist(), [0, 1, 0, 1])
        np.testing.assert_array_equal(result.filter(like="Flag").sum(axis=1), np.ones(4))
        computed = report_metrics(result)
        self.assertEqual([computed[key] for key in ("tn", "fp", "fn", "tp")], [1, 1, 1, 1])
        self.assertEqual(computed["f1_loss"], 0.5)

    def test_rejects_invalid_contract(self):
        invalid = [
            self.raw.iloc[:3],
            pd.concat([self.raw, self.raw.iloc[:1]]),
            self.raw.assign(ActualIsLoss=0),
            self.raw.assign(LossScore=np.nan),
            self.raw.assign(LossScore=1.1),
            self.raw.assign(PredictedIsLoss=1),
        ]
        for rows in invalid:
            with self.subTest(rows=rows):
                with self.assertRaises(ValueError):
                    standardize(rows, self.actual, "rf", "features_15")

    def test_rf_adapter_exports_frozen_classifier_scores(self):
        X = pd.DataFrame({"Sales": [1, 3, 1, 3, 1, 3],
                          "Category": ["A", "B", "A", "B", "A", "B"]},
                         index=[1, 2, 3, 4, 5, 6])
        y = pd.Series([0, 1, 0, 1, 0, 1], index=X.index)
        config = {"seed": 42, "categorical_features": ["Category"]}
        params = {"model__max_depth": None, "model__min_samples_leaf": 1}
        model, rows, _, _, encoded = fit_rf(X, y, X, y, list(X), config, params)
        self.assertEqual(model.named_steps["model"].n_estimators, 100)
        self.assertEqual(encoded, 3)
        self.assertEqual(rows.RowID.tolist(), X.index.tolist())
        np.testing.assert_array_equal(rows.PredictedIsLoss, model.predict(X))
        np.testing.assert_array_equal(rows.PredictedIsLoss, rows.LossScore.gt(0.5))

    def test_paired_errors_join_on_row_id(self):
        rf = standardize(self.raw, self.actual, "rf", "features_15")
        changed = self.raw.copy()
        changed.loc[changed.RowID.eq(30), ["LossScore", "PredictedIsLoss"]] = [0.7, 1]
        knn = standardize(changed, self.actual, "knn", "features_15").iloc[::-1]
        result = paired_errors(knn, rf, "features_15")
        self.assertEqual((result["BothCorrect"], result["BothIncorrect"], result["OnlyKNNCorrect"]),
                         (2, 1, 1))
        self.assertEqual((result["BothDetectLoss"], result["OnlyKNNDetectsLoss"]), (1, 1))
        with self.assertRaises(ValueError):
            paired_errors(knn.iloc[:3], rf, "features_15")
