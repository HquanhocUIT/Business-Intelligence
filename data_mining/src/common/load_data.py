import json
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[3]


def load_splits():
    config = json.loads((ROOT / "config/experiment.json").read_text(encoding="utf-8"))
    row_id = config["row_id_column"]
    order_date = config["order_date_column"]

    data = pd.read_csv(
        ROOT / "dataset/raw/Superstore.csv",
        encoding=config["source_encoding"],
        dtype={row_id: "Int64", "Postal Code": "string", "Profit": "float64"},
    ).set_index(row_id, verify_integrity=True)

    dates = pd.to_datetime(data[order_date], format=config["source_date_format"])
    if data.index.hasnans or dates.isna().any() or not np.isfinite(data["Profit"]).all():
        raise ValueError("CSV có Row ID, ngày đặt hoặc lợi nhuận bị thiếu hay sai.")

    data["Year"] = dates.dt.year
    data["Quarter"] = dates.dt.quarter
    data["Month"] = dates.dt.month
    data["Weekday"] = dates.dt.dayofweek
    target = config["target"]
    data[target] = data["Profit"].lt(0).astype("int8")

    splits = {}
    seen_ids = set()
    for name, years in config["split_years"].items():
        path = ROOT / f"dataset/splits/{name}_row_ids.csv"
        ids = pd.read_csv(path, dtype={row_id: "Int64"})[row_id]
        if ids.empty or ids.isna().any() or ids.duplicated().any():
            raise ValueError(f"{path.name} rỗng, thiếu ID hoặc có ID trùng.")
        if seen_ids.intersection(ids):
            raise ValueError(f"{path.name} có ID đã xuất hiện ở tập khác.")

        rows = data.loc[ids]
        if not rows["Year"].isin(years).all():
            raise ValueError(f"{path.name} có dòng sai năm đặt hàng.")

        splits[name] = (rows[config["features_16"]], rows[target])
        seen_ids.update(ids)

    if len(seen_ids) != len(data):
        raise ValueError("Ba tập chưa bao phủ toàn bộ CSV gốc.")

    return splits


if __name__ == "__main__":
    for name, (X, y) in load_splits().items():
        print(f"{name}: X={X.shape}, y={y.shape}, lỗ={y.sum()}")