"""Compare the production Desktop model against independent SQL and Python results."""

import argparse
import json
import math
from pathlib import Path
from queue import Queue
import subprocess
from threading import Thread

import pandas as pd

from data_mining.src.integration.compare import OUTPUT, ROOT


EVIDENCE = ROOT / "evidence/ml_integration"
WAREHOUSE_FIELDS = ["RowID", "ActualIsLoss", "Category", "Region", "DiscountGroup",
                    "SubCategory", "State", "Segment", "Year"]
DIMENSIONS = {
    "Category": "DimProduct", "Region": "DimGeography", "DiscountGroup": "DimDiscount",
    "SubCategory": "DimProduct", "State": "DimGeography", "Segment": "DimCustomer", "Year": "DimDate",
}
WAREHOUSE_SQL = """
SET NOCOUNT ON;
SELECT f.RowID, f.IsLoss, p.Category, g.Region, d.DiscountGroup, p.SubCategory,
       g.State, c.Segment, dt.[Year]
FROM dbo.FactSales f
JOIN dbo.DimDate dt ON dt.DateKey = f.DateKey
JOIN dbo.DimProduct p ON p.ProductKey = f.ProductKey
JOIN dbo.DimGeography g ON g.GeographyKey = f.GeographyKey
JOIN dbo.DimDiscount d ON d.DiscountKey = f.DiscountKey
JOIN dbo.DimCustomer c ON c.CustomerKey = f.CustomerKey
ORDER BY f.RowID;
"""
BUSINESS = {
    "Total Sales": 2297200.8603, "Total Profit": 286397.0217, "Total Orders": 5009,
    "Total Customers": 793, "Total Sales Lines": 9994, "Loss Lines": 1871,
    "Total Quantity": 37873, "Loss Rate": 1871 / 9994,
    "Profit Margin": 286397.0217 / 2297200.8603,
    "Average Order Value": 2297200.8603 / 5009, "Average Discount": 0.15620272163297977,
}


class ReadOnlyMCP:
    def __init__(self, node, port=None):
        entry = ROOT / ".tools/powerbi/node_modules/@microsoft/powerbi-modeling-mcp/index.js"
        self.process = subprocess.Popen([node, str(entry), "--start", "--readonly"], cwd=ROOT,
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            text=True, encoding="utf-8")
        self.messages = Queue()
        self.counter = 0
        Thread(target=self._read, daemon=True).start()
        try:
            self.request("initialize", {"protocolVersion": "2024-11-05", "capabilities": {},
                "clientInfo": {"name": "N9-readonly-check", "version": "1"}})
            self.send("notifications/initialized", {})
            if port is None:
                instances = self.call("connection_operations", operation="ListLocalInstances")["data"]
                matches = [row for row in instances if row["parentProcessName"] == "PBIDesktop"
                           and row["parentWindowTitle"].startswith("Superstore_BI")]
                if len(matches) != 1:
                    raise ValueError("Use --port when several Superstore Desktop models are running")
                port = matches[0]["port"]
            self.call("connection_operations", operation="Connect",
                      connectionString=f"Data Source=localhost:{port}")
        except Exception:
            self.close()
            raise

    def _read(self):
        for line in self.process.stdout:
            try:
                message = json.loads(line)
            except ValueError:
                continue
            self.messages.put(message)

    def send(self, method, params, identifier=None):
        request = {"jsonrpc": "2.0", "method": method, "params": params}
        if identifier is not None:
            request["id"] = identifier
        self.process.stdin.write(json.dumps(request) + "\n")
        self.process.stdin.flush()

    def request(self, method, params):
        self.counter += 1
        self.send(method, params, self.counter)
        while True:
            reply = self.messages.get(timeout=35)
            if reply.get("id") == self.counter:
                if "error" in reply:
                    raise ValueError(reply["error"])
                return reply["result"]

    def call(self, name, **args):
        response = self.request("tools/call", {"name": name, "arguments": {"request": args}})
        result = json.loads(response["content"][0]["text"])
        if response.get("isError") or result.get("success") is False:
            raise ValueError(result)
        return result

    def dax(self, query):
        result = self.call("dax_query_operations", operation="Execute", query=query,
                           resultMode="Inline", maxRows=2000, timeoutSeconds=20)
        if "data" not in result:
            raise ValueError(result)
        return result["data"]["rows"]

    def close(self):
        self.process.stdin.close()
        try:
            self.process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.process.terminate()
            self.process.wait(timeout=5)


def warehouse(server):
    output = subprocess.check_output(["sqlcmd", "-S", server, "-E", "-d", "SuperstoreDW",
        "-b", "-h", "-1", "-W", "-s", "|", "-Q", WAREHOUSE_SQL], text=True)
    from io import StringIO
    rows = pd.read_csv(StringIO(output), sep="|", names=WAREHOUSE_FIELDS)
    if not rows.RowID.is_unique or len(rows) != 9994:
        raise ValueError("Unexpected warehouse RowID dimension")
    return rows


def expected(part, single):
    def divide(num, den):
        return num / den if den else None

    n = len(part)
    values = {"Test Sales Lines": part.RowID.nunique() or None, "Prediction Count": n or None}
    scored = ["Actual Loss Lines", "Predicted Loss Lines", "True Positives", "True Negatives",
              "False Positives", "False Negatives", "Accuracy", "Precision", "Recall",
              "F1 Score", "Specificity", "False Negative Rate", "False Positive Rate",
              "Actual Loss Rate", "Predicted Loss Rate"]
    values.update(dict.fromkeys(scored))
    if single and n:
        tp, tn, fp, fn = [int(part[field].sum()) for field in (
            "TruePositiveFlag", "TrueNegativeFlag", "FalsePositiveFlag", "FalseNegativeFlag")]
        values.update(zip(scored, (tp+fn, tp+fp, tp, tn, fp, fn, (tp+tn)/n,
            divide(tp, tp+fp), divide(tp, tp+fn), divide(2*tp, 2*tp+fp+fn),
            divide(tn, tn+fp), divide(fn, fn+tp), divide(fp, fp+tn), (tp+fn)/n, (tp+fp)/n)))
    return values


def matches(wanted, got):
    if wanted is None or got is None:
        return wanted is got
    if isinstance(wanted, (float, int)) and isinstance(got, (float, int)):
        return math.isclose(wanted, got, rel_tol=1e-12, abs_tol=1e-11)
    return wanted == got


def value_list(values):
    return "{" + ", ".join(json.dumps(value, ensure_ascii=False) for value in values) + "}"


def dax_row(expressions, filters):
    body = ", ".join(f'"{key}", {expression}' for key, expression in expressions.items())
    terms = (", " + ", ".join(filters)) if filters else ""
    return f"EVALUATE CALCULATETABLE(ROW({body}){terms})"


def verify_ml(mcp, facts):
    predictions = pd.read_csv(OUTPUT / "predictions.csv").merge(
        facts, on="RowID", how="left", suffixes=("", "_sql"), validate="many_to_one",
    )
    if (
        len(predictions) != 13248 or not predictions["Year"].eq(2017).all()
        or not predictions.ActualIsLoss.eq(predictions.ActualIsLoss_sql).all()
    ):
        raise ValueError("Warehouse coverage, year or actual label mismatch")

    summary = pd.read_csv(OUTPUT / "experiments.csv").set_index("ExperimentID")
    cases = []
    for experiment, part in predictions.groupby("ExperimentID"):
        standard = {
            "All": {}, "Furniture": {"Category": "Furniture"}, "Technology": {"Category": "Technology"},
            "West": {"Region": "West"}, "Discount0": {"DiscountGroup": "0%"},
            "No rows": {"Year": 2015}, "Subcategory": {"SubCategory": "Tables"},
            "State": {"State": "Texas"}, "Segment": {"Segment": "Consumer"},
        }
        groups = part.groupby(["Category", "State", "DiscountGroup"])
        for key, group in groups:
            if group.ActualIsLoss.sum() == 0 and "No actual positives" not in standard:
                standard["No actual positives"] = dict(zip(groups.keys, key))
            if group.PredictedIsLoss.sum() == 0 and "No predicted positives" not in standard:
                standard["No predicted positives"] = dict(zip(groups.keys, key))
        if len(standard) != 11:
            raise ValueError(f"Missing zero-denominator contexts for {experiment}")
        cases.extend((description, [experiment], filters) for description, filters in standard.items())
    cases.extend([("Multiple models", ["knn_15", "rf_16"], {}), ("All experiments", [], {})])
    records = []
    for description, keys, filters in cases:
        part = predictions[predictions.ExperimentID.isin(keys)] if keys else predictions
        terms = []
        if keys:
            terms.append(f"TREATAS({value_list(keys)}, DimMLExperiment[ExperimentID])")
        for column, value in filters.items():
            part = part[part[column].eq(value)]
            terms.append(f"TREATAS({value_list([value])}, {DIMENSIONS[column]}[{column}])")
        want = expected(part, len(keys) == 1)
        for metric in ("Test ROC AUC", "Test Average Precision"):
            want[metric] = summary.loc[keys[0], metric] if len(keys) == 1 else None
        want["Warehouse Total Sales"] = BUSINESS["Total Sales"] if not filters else None
        expressions = {name: f"[ML {name}]" for name in want if name != "Warehouse Total Sales"}
        if not filters:
            expressions["Warehouse Total Sales"] = "[Total Sales]"
        else:
            del want["Warehouse Total Sales"]
        got = mcp.dax(dax_row(expressions, terms))[0]
        for name, value in want.items():
            actual = got.get(f"[{name}]")
            records.append({
                "Context": description, "Experiments": ",".join(keys) or "All",
                "Warehouse Filters": json.dumps(filters), "Metric": name,
                "Expected": value, "DAX": actual, "Status": "PASS" if matches(value, actual) else "FAIL",
            })
    return pd.DataFrame(records)


def verify_bi(mcp):
    root = ROOT / "deliverables/powerbi/N7_Validation"
    definition = json.loads((root / "n7_queries.json").read_text(encoding="utf-8-sig"))
    queries = dict(definition["queries"]) if isinstance(definition["queries"], dict) else {
        key: dax for key, dax in definition["queries"]
    }
    reference = {}
    for path in sorted(root.glob("n7_live_n7_*.jsonl")):
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            item = json.loads(line)
            reference[item["key"]] = item["data"]
    result = []
    for key, query in queries.items():
        prior = reference[key]
        current = mcp.dax(query)
        if len(prior) != len(current):
            raise ValueError(f"N7 population changed: {key}")
        for idx, (want, got) in enumerate(zip(prior, current)):
            for metric, value in want.items():
                actual = got.get(metric)
                result.append({"Check": key, "Row": idx + 1, "Field": metric,
                               "Status": "PASS" if matches(value, actual) else "FAIL"})
    expressions = {name: f"[{name}]" for name in BUSINESS}
    live = mcp.dax(dax_row(expressions, []))[0]
    for name, value in BUSINESS.items():
        result.append({"Check": "N6 KPIs", "Row": 1, "Field": name,
                       "Status": "PASS" if matches(value, live.get(f"[{name}]")) else "FAIL"})
    return pd.DataFrame(result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--node", default="node")
    parser.add_argument("--server", default=r".\HOANGNGUYEN")
    parser.add_argument("--port", type=int)
    args = parser.parse_args()
    facts = warehouse(args.server)
    mcp = ReadOnlyMCP(args.node, args.port)
    try:
        ml = verify_ml(mcp, facts)
        EVIDENCE.mkdir(exist_ok=True)
        ml.to_csv(EVIDENCE / "N9_13_ML_DAX_Acceptance_Test.csv", index=False)
        bi = verify_bi(mcp)
        bi.to_csv(EVIDENCE / "N9_14_BI_Regression.csv", index=False)
        for name, rows in (("ML DAX", ml), ("Existing BI", bi)):
            counts = rows.Status.value_counts().to_dict()
            print(name, counts)
            if "FAIL" in counts:
                raise SystemExit(1)
    finally:
        mcp.close()


if __name__ == "__main__":
    main()
