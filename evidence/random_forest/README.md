# Random Forest figures

These five PNGs visualize the saved N9 predictions for RF 15 and RF 16. Rendering
does not retrain models or select parameters using the test set.

Run from the repository root with Python 3.11:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m data_mining.src.random_forest.plot_results
```

The script discovers `experiments.csv` and `predictions.csv` in
`deliverables/ml_integration`, then `evidence/ml_integration`. Both CSVs must be
present in the same directory. Use `--ml-dir`, `--ranking` or `--output` to specify
other paths. Default paths are resolved relative to the repository.

Inputs and checks:

- The shared N9 CSVs in `evidence/ml_integration` contain four experiments and
  13,248 prediction records, with 3,312 distinct test Row IDs per experiment.
- RF plots use the `rf_15` and `rf_16` experiments. Each has 620 actual loss lines
  from the 2017 test set. Predicted loss means `LossScore > 0.50`.
- Before plotting, the script recomputes six test metrics and all four confusion
  counts for each RF experiment and compares them with `experiments.csv`.
- Feature importance comes from the saved 2016 validation ranking at
  `data_mining/results/feature_selection/20261212T042826_151225Z/ranking.csv`.
  Whiskers show one standard deviation across five shuffles; values are F1
  decreases in percentage points.

| File | Content |
| --- | --- |
| [01_RF_Confusion_Matrices.png](01_RF_Confusion_Matrices.png) | Test confusion matrices for both feature sets |
| [02_RF_ROC_Curve.png](02_RF_ROC_Curve.png) | ROC curves and ROC AUC |
| [03_RF_Precision_Recall_Curve.png](03_RF_Precision_Recall_Curve.png) | Precision-recall curves and average precision |
| [04_RF_Permutation_Feature_Importance.png](04_RF_Permutation_Feature_Importance.png) | Validation permutation importance |
| [05_RF_15_vs_RF_16_Performance.png](05_RF_15_vs_RF_16_Performance.png) | Test metric comparison |

The 2017 test set was observed in earlier project exploration; these figures
retain that limitation and do not establish performance on unseen future data.
