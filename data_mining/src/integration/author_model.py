"""Apply the N9 TMDL additions to the consolidated local Power BI project."""

import csv
import json

from data_mining.src.integration.compare import OUTPUT, ROOT


PROJECT = ROOT / "deliverables/powerbi/Superstore_BI"
REPORT = PROJECT / "Superstore_BI.Report"
MODEL = PROJECT / "Superstore_BI.SemanticModel/definition"

FLAG_MEASURES = {
    "ML True Positives": "TruePositiveFlag", "ML True Negatives": "TrueNegativeFlag",
    "ML False Positives": "FalsePositiveFlag", "ML False Negatives": "FalseNegativeFlag",
}
MEASURES = {
    "ML Test Sales Lines": "DISTINCTCOUNT(MLPredictions[RowID])",
    "ML Prediction Count": "COUNTROWS(MLPredictions)",
    "ML Confusion Count": "IF(HASONEVALUE(DimMLExperiment[ExperimentID]), [ML Prediction Count])",
    **{name: f"IF(HASONEVALUE(DimMLExperiment[ExperimentID]), SUM(MLPredictions[{field}]))"
       for name, field in FLAG_MEASURES.items()},
    "ML Actual Loss Lines": "IF(NOT ISBLANK([ML Confusion Count]), [ML True Positives] + [ML False Negatives])",
    "ML Predicted Loss Lines": "IF(NOT ISBLANK([ML Confusion Count]), [ML True Positives] + [ML False Positives])",
    "ML Correct Predictions": "IF(NOT ISBLANK([ML Confusion Count]), [ML True Positives] + [ML True Negatives])",
    "ML Incorrect Predictions": "IF(NOT ISBLANK([ML Confusion Count]), [ML False Positives] + [ML False Negatives])",
    "ML Accuracy": "DIVIDE([ML Correct Predictions], [ML Confusion Count])",
    "ML Precision": "DIVIDE([ML True Positives], [ML Predicted Loss Lines])",
    "ML Recall": "DIVIDE([ML True Positives], [ML Actual Loss Lines])",
    "ML F1 Score": "DIVIDE(2 * [ML True Positives], 2 * [ML True Positives] + [ML Incorrect Predictions])",
    "ML Specificity": "DIVIDE([ML True Negatives], [ML True Negatives] + [ML False Positives])",
    "ML False Negative Rate": "DIVIDE([ML False Negatives], [ML Actual Loss Lines])",
    "ML False Positive Rate": "DIVIDE([ML False Positives], [ML True Negatives] + [ML False Positives])",
    "ML Actual Loss Rate": "DIVIDE([ML Actual Loss Lines], [ML Confusion Count])",
    "ML Predicted Loss Rate": "DIVIDE([ML Predicted Loss Lines], [ML Confusion Count])",
    "ML Active Experiment": "SELECTEDVALUE(DimMLExperiment[Experiment], \"Select one experiment\")",
    "ML Detail Subcategory": "IF(HASONEVALUE(MLPredictions[RowID]), LOOKUPVALUE(DimProduct[SubCategory], DimProduct[ProductKey], LOOKUPVALUE(FactSales[ProductKey], FactSales[RowID], SELECTEDVALUE(MLPredictions[RowID]))))",
    "ML Detail Region": "IF(HASONEVALUE(MLPredictions[RowID]), LOOKUPVALUE(DimGeography[Region], DimGeography[GeographyKey], LOOKUPVALUE(FactSales[GeographyKey], FactSales[RowID], SELECTEDVALUE(MLPredictions[RowID]))))",
    "ML Detail Discount": "IF(HASONEVALUE(MLPredictions[RowID]), LOOKUPVALUE(FactSales[Discount], FactSales[RowID], SELECTEDVALUE(MLPredictions[RowID])))",
}
PERCENT = {"ML Accuracy", "ML Precision", "ML Recall", "ML F1 Score", "ML Specificity",
           "ML Detail Discount", *(name for name in MEASURES if name.endswith("Rate"))}
JSON_ROOT = "https://developer.microsoft.com/json-schemas/fabric/"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def append_once(path, sentinel, text):
    original = path.read_text(encoding="utf-8-sig")
    if sentinel not in original:
        path.write_text(original.rstrip() + "\n\n" + text.rstrip() + "\n", encoding="utf-8")


def table(name, filename, text_fields, decimals, pct, measures):
    with (OUTPUT / filename).open(encoding="utf-8", newline="") as handle:
        fields = next(csv.reader(handle))
    blocks, transforms = [f"table {name}"], []
    for field in fields:
        named = f"'{field}'" if " " in field else field
        kind, m_type = ("string", "type text") if field in text_fields else (
            ("double", "type number") if field in decimals else ("int64", "Int64.Type"))
        fmt = "\n\t\tformatString: 0.00%" if field in pct else (
            "\n\t\tformatString: 0.0000" if field == "LossScore" else "")
        blocks.append(f"\tcolumn {named}\n\t\tdataType: {kind}{fmt}\n"
                      f"\t\tsummarizeBy: none\n\t\tsourceColumn: {field}")
        transforms.append('{"' + field + '", ' + m_type + '}')
    for item, expression in measures.items():
        fmt = "\n\t\tformatString: 0.00%" if item in PERCENT or item.removeprefix("ML ") in pct else ""
        blocks.append(f"\tmeasure '{item}' = {expression}{fmt}\n\t\tdisplayFolder: N9 Loss Risk")
    blocks.append(f"""\tpartition {name} = m
\t\tmode: import
\t\tsource =
\t\t\t\tlet
\t\t\t\t    Source = Csv.Document(File.Contents(MLArtifactFolder & "/{filename}"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
\t\t\t\t    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
\t\t\t\t    Typed = Table.TransformColumnTypes(Headers, {{{", ".join(transforms)}}}, "en-US")
\t\t\t\tin
\t\t\t\t    Typed""")
    (MODEL / "tables" / f"{name}.tmdl").write_text("\n\n".join(blocks) + "\n", encoding="utf-8")


def apply():
    metadata = read_json(OUTPUT / "comparison_run.json")
    if not metadata["preferred"]:
        raise ValueError("Generate the validated N9 exports first")
    pct = {f"{split} {metric}" for split in ("Validation", "Test")
           for metric in ("Accuracy", "Precision", "Recall", "F1", "ROC AUC",
                          "Average Precision", "Specificity")}
    static = {f"ML {metric}": f"SELECTEDVALUE(DimMLExperiment[{metric}])"
              for metric in sorted(pct)}
    static.update({f"ML Test {name}": f"SELECTEDVALUE(DimMLExperiment[Test {name}])"
                   for name in ("FN", "FP")})
    table("DimMLExperiment", "experiments.csv",
          {"ExperimentID", "Experiment", "Model", "Configuration", "Selection"},
          pct | {"Fit Seconds", "Predict Seconds"}, pct, static)
    table("MLPredictions", "predictions.csv",
          {"ExperimentID", "Model", "FeatureSet", "DatasetSplit", "ActualClass", "PredictedClass", "Outcome"},
          {"LossScore", "DecisionThreshold"}, set(), MEASURES)
    append_once(MODEL / "model.tmdl", "ref table MLPredictions",
                "ref table DimMLExperiment\nref table MLPredictions")
    append_once(MODEL / "expressions.tmdl", "expression MLArtifactFolder",
                f'expression MLArtifactFolder = "{OUTPUT.as_posix()}" meta '
                '[IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]\n'
                '\n\tannotation PBI_ResultType = Text')
    append_once(MODEL / "relationships.tmdl", "MLPredictions.RowID", """relationship 7522174c-ec4f-43a3-a5a8-80de944b0901
\tfromColumn: MLPredictions.RowID
\ttoColumn: FactSales.RowID

relationship 7522174c-ec4f-43a3-a5a8-80de944b0902
\tfromColumn: MLPredictions.ExperimentID
\ttoColumn: DimMLExperiment.ExperimentID""")
    for path, schema in (
        (PROJECT / "Superstore_BI.pbip", "pbip/pbipProperties/1.0.0/schema.json"),
        (REPORT / "definition.pbir", "item/report/definitionProperties/2.0.0/schema.json"),
    ):
        data = read_json(path)
        if "$schema" not in data:
            write_json(path, {"$schema": JSON_ROOT + schema, **data})


if __name__ == "__main__":
    apply()
