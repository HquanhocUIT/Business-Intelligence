"""Add the two native N9 report pages to the local Power BI project."""

from data_mining.src.integration.author_model import REPORT, read_json, write_json
from data_mining.src.integration.compare import OUTPUT


PAGES = REPORT / "definition/pages"
RISK = "a7090000000000000001"
COMPARISON = "a7090000000000000002"
PRODUCT = "a7030000000000000003"
EXECUTIVE = "df31ed4b094d750b8c59"
NAVY, BLUE, RED, GREEN = "#142D4E", "#118DFF", "#BB344A", "#087C67"


def template(suffix):
    entity, page = (("b704", "a7040000000000000004") if suffix == "b"
                    else ("b703", PRODUCT))
    return read_json(PAGES / page / "visuals" / (entity + suffix.zfill(16)) / "visual.json")


def expr(value):
    return {"expr": {"Literal": {"Value": value}}}


def field(entity, prop, kind="Column", label=None):
    result = {
        "field": {kind: {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}},
        "queryRef": f"{entity}.{prop}", "nativeQueryRef": prop,
    }
    if label:
        result["displayName"] = label
    return result


def ml(prop, label=None):
    return field("MLPredictions", "ML " + prop, "Measure", label)


def static(prop, label=None):
    return field("DimMLExperiment", "ML " + prop, "Measure", label)


class Page:
    def __init__(self, name, title):
        self.name = name
        self.index = 0
        self.root = PAGES / name
        sample = read_json(PAGES / "a7060000000000000006/page.json")
        self.metadata = {key: sample[key] for key in ("$schema", "displayOption", "width", "height")}
        self.metadata.update(name=name, displayName=title)

    def save(self):
        write_json(self.root / "page.json", self.metadata)

    def add(self, obj, position):
        self.index += 1
        name = f"b{self.name[1:15]}{self.index:05x}"
        x, y, width, height = position
        obj.update(name=name, position=dict(x=x, y=y, width=width, height=height,
                                           z=self.index * 1000, tabOrder=self.index * 1000))
        write_json(self.root / "visuals" / name / "visual.json", obj)
        return name

    def text(self, message, position, *, banner=False, points=16):
        obj = template("1")
        visual = obj["visual"]
        text = visual["objects"]["general"][0]["properties"]["paragraphs"][0]["textRuns"][0]
        text["value"] = message
        text["textStyle"] = {
            "fontSize": f"{points}pt", "color": "#FFFFFF" if banner else NAVY,
            "fontWeight": "bold" if banner else "normal",
        }
        if not banner:
            visual["visualContainerObjects"].pop("background", None)
        self.add(obj, position)

    def query(self, obj, position, fields, title=None):
        visual = obj["visual"]
        visual["query"] = {"queryState": {
            role: {"projections": projections} for role, projections in fields.items()
        }}
        if title:
            visual.setdefault("visualContainerObjects", {})["title"] = [{
                "properties": {"show": expr("true"), "text": expr(f"'{title}'"),
                               "fontSize": expr("17D")}
            }]
        return self.add(obj, position)

    def card(self, prop, label, position):
        obj = template("2")
        obj["visual"]["objects"] = {"value": [{"properties": {
            "fontSize": expr("24D"), "labelDisplayUnits": expr("1D"),
        }, "selector": {"id": "default"}}]}
        self.query(obj, position, {"Data": [ml(prop, label)]})

    def slicer(self, entity, prop, position, initial=None):
        obj = template("14")
        if initial:
            objects = obj["visual"]["objects"]
            objects["selection"] = [{"properties": {"singleSelect": expr("true")}}]
            objects["general"][0]["properties"]["filter"] = {"filter": {
                "Version": 2, "From": [{"Name": "d", "Entity": entity, "Type": 0}],
                "Where": [{"Condition": {"In": {
                    "Expressions": [{"Column": {
                        "Expression": {"SourceRef": {"Source": "d"}}, "Property": prop,
                    }}], "Values": [[{"Literal": {"Value": f"'{initial}'"}}]],
                }}}],
            }}
        return self.query(obj, position, {"Values": [field(entity, prop)]})

    def chart(self, category, values, title, position, colors):
        obj = template("7")
        objects = obj["visual"]["objects"]
        objects["labels"][0]["properties"]["show"] = expr("false")
        objects["dataPoint"] = [
            {"properties": {"fill": {"solid": {"color": expr(f"'{color}'")}}}, **(
                {"selector": {"metadata": values[i]["queryRef"]}} if len(colors) > 1 else {}
            )} for i, color in enumerate(colors)
        ]
        self.query(obj, position, {"Category": [category], "Y": values}, title)

    def matrix(self):
        obj = template("a")
        visual = obj["visual"]
        visual.pop("expansionStates", None)
        visual["objects"].pop("columnFormatting", None)
        self.query(obj, (28, 314, 490, 279), {
            "Rows": [field("MLPredictions", "ActualClass", label="Actual class")],
            "Columns": [field("MLPredictions", "PredictedClass", label="Predicted class")],
            "Values": [ml("Confusion Count", "Count")],
        }, "Confusion matrix | actual by predicted")

    def table(self, fields, title, position, size="16D"):
        obj = template("b")
        properties = obj["visual"]["objects"]
        for name in ("values", "columnHeaders"):
            properties[name][0]["properties"]["fontSize"] = expr(size)
        properties["total"][0]["properties"]["totals"] = expr("false")
        return self.query(obj, position, {"Values": fields}, title)


def risk_page(initial):
    page = Page(RISK, "06 - Loss Prediction & Risk Analysis")
    page.text("SUPERSTORE | LOSS PREDICTION & RISK ANALYSIS", (0, 0, 1920, 58),
              banner=True, points=24)
    page.text("Historical test evaluation · 2017  /  Positive class: loss", (28, 65, 1260, 43))
    for entity, prop, x, width, selection in [
        ("DimMLExperiment", "Experiment", 28, 420, initial),
        ("DimProduct", "Category", 465, 340, None),
        ("DimGeography", "Region", 821, 300, None),
        ("DimDiscount", "DiscountGroup", 1137, 360, None),
        ("MLPredictions", "Outcome", 1513, 379, None),
    ]:
        sid = page.slicer(entity, prop, (x, 108, width, 82), selection)
        if prop == "Outcome":
            outcome_id = sid
    for i, (metric, label) in enumerate([
        ("Test Sales Lines", "Test sales lines"), ("Actual Loss Lines", "Actual losses"),
        ("Predicted Loss Lines", "Flagged losses"), ("True Positives", "Detected losses"),
        ("False Negatives", "Missed losses"), ("F1 Score", "F1 · loss class"),
    ]):
        page.card(metric, label, (28 + i * 312, 202, 304, 100))
    page.matrix()
    page.chart(field("DimProduct", "Category"), [
        ml("Predicted Loss Lines", "Flagged"), ml("Actual Loss Lines", "Actual"),
    ], "Flagged and actual losses by category", (530, 314, 680, 279), (BLUE, GREEN))
    page.chart(field("DimDiscount", "DiscountGroup"), [ml("False Negatives", "Missed losses")],
               "Missed losses by discount band", (1222, 314, 670, 279), (RED,))
    for i, metric in enumerate(("Accuracy", "Precision", "Recall", "F1 Score", "Specificity")):
        page.card(metric, metric, (28 + i * 374, 606, 366, 91))
    detail_id = page.table([
        field("MLPredictions", "RowID"), ml("Detail Subcategory", "Subcategory"),
        ml("Detail Region", "Region"), ml("Detail Discount", "Discount"),
        field("MLPredictions", "ActualClass", label="Actual"),
        field("MLPredictions", "PredictedClass", label="Predicted"),
        field("MLPredictions", "LossScore", label="Loss score"),
        field("MLPredictions", "Outcome"), ml("Confusion Count", "Prediction"),
    ], "Sales-line details | use Outcome to inspect errors", (28, 709, 1864, 303))
    page.text("Historical predictions. Loss scores are uncalibrated. Select one experiment for performance and error counts.",
              (28, 1023, 1864, 44), points=15)
    page.metadata["visualInteractions"] = [
        {"source": outcome_id, "target": path.name, "type": "NoFilter"}
        for path in sorted((page.root / "visuals").iterdir())
        if path.is_dir() and path.name not in {outcome_id, detail_id}
    ]
    page.save()


def comparison_page(initial):
    page = Page(COMPARISON, "07 - Machine Learning Comparison")
    page.text("SUPERSTORE | MACHINE LEARNING COMPARISON", (0, 0, 1920, 58),
              banner=True, points=24)
    page.text("Validation 2016  /  Test 2017  /  Positive class: loss  /  15 or 16 original features",
              (28, 65, 1864, 42))
    experiment = field("DimMLExperiment", "Experiment")
    names = ("Accuracy", "Precision", "Recall", "F1", "ROC AUC", "Average Precision", "FN", "FP")
    page.table([experiment] + [static("Test " + prop, prop) for prop in names],
               "Test 2017 | full-test metrics by experiment", (28, 114, 1864, 282), size="14D")
    page.chart(experiment, [static("Validation F1", "Validation 2016"), static("Test F1", "Test 2017")],
               "F1 by algorithm and feature set", (28, 408, 610, 307), (BLUE, GREEN))
    page.chart(experiment, [static("Test Precision", "Precision"), static("Test Recall", "Recall")],
               "Test 2017 | Precision and recall", (650, 408, 610, 307), (BLUE, GREEN))
    page.chart(experiment, [static("Test FN", "Missed losses"), static("Test FP", "False alerts")],
               "Test 2017 | Classification errors", (1272, 408, 620, 307), (RED, BLUE))
    page.table([experiment] + [static("Validation " + prop, prop) for prop in names[:6]],
               "Validation 2016 | selection metrics", (28, 731, 1210, 253), size="13D")
    page.text(f"Validation choice: {initial}. Selection uses loss-class F1. "
              "Review missed losses and false alerts together before deployment.",
              (1254, 731, 638, 124), points=18)
    page.text("The 15-feature set excludes Weekday. KNN also uses a different K. "
              "ROC-AUC and Average Precision summarize each full split.",
              (1254, 861, 638, 123), points=17)
    page.text("Historical evaluation on the same sales lines. Scores are uncalibrated. "
              "Future performance requires fresh validation.", (28, 1018, 1864, 46), points=15)
    page.save()


def apply():
    model, count = read_json(OUTPUT / "comparison_run.json")["preferred"].split("_")
    initial = f"{'KNN' if model == 'knn' else 'Random Forest'} | {count} features"
    risk_page(initial)
    comparison_page(initial)
    path = PAGES / "pages.json"
    metadata = read_json(path)
    base = [name for name in metadata["pageOrder"] if name not in (RISK, COMPARISON)]
    metadata.update(pageOrder=[*base[:5], RISK, COMPARISON, *base[5:]], activePageName=EXECUTIVE)
    write_json(path, metadata)


if __name__ == "__main__":
    apply()
