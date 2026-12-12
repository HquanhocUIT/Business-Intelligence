import json
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
config = json.loads((ROOT / "config/experiment.json").read_text(encoding="utf-8"))
row_id = config["row_id_column"]
order_date = config["order_date_column"]

data = pd.read_csv(
    ROOT / "dataset/raw/Superstore.csv",
    encoding=config["source_encoding"],
    usecols=[row_id, order_date, "Profit"],
    dtype={row_id: "Int64", "Profit": "float64"},
)
if data.isna().any().any() or not np.isfinite(data["Profit"]).all():
    raise ValueError("CSV có Row ID, Order Date hoặc Profit bị thiếu hay sai.")
if data[row_id].duplicated().any() or (data[row_id] <= 0).any():
    raise ValueError("Row ID phải là số nguyên dương và không trùng.")

year = pd.to_datetime(data[order_date], format=config["source_date_format"]).dt.year
year_to_split = {
    year: name for name, years in config["split_years"].items() for year in years
}
split = year.map(year_to_split)
if split.isna().any():
    raise ValueError("Có ngày đặt hàng nằm ngoài các năm trong cấu hình.")

expected = {"train": (4095, 774), "validation": (2587, 477), "test": (3312, 620)}
outputs = {}
for name, target in expected.items():
    rows = data.loc[split.eq(name)]
    actual = len(rows), int(rows["Profit"].lt(0).sum())
    if actual != target:
        raise ValueError(f"{name}: đọc được {actual}, kỳ vọng {target} (số dòng, số lỗ).")
    outputs[name] = rows[[row_id]].sort_values(row_id)
    print(f"{name}: {actual[0]} dòng, {actual[1]} dòng lỗ")

for name, row_ids in outputs.items():
    row_ids.to_csv(ROOT / f"dataset/splits/{name}_row_ids.csv", index=False)