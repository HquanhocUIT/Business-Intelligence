import csv
import importlib.metadata
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ProjectContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = json.loads((ROOT / "config/experiment.json").read_text(encoding="utf-8"))

    def test_shared_features_exclude_target_and_identifiers(self):
        features = self.config["features_16"]
        self.assertEqual(len(features), 16)
        self.assertEqual(len(set(features)), 16)
        forbidden = {"Profit", "IsLoss", "Row ID", "Order ID", "Customer ID",
                     "Product ID", "Customer Name", "Ship Date"}
        self.assertFalse(forbidden.intersection(features))
        drops = self.config["features_15_drop"]
        self.assertEqual(len(drops), 1)
        self.assertTrue(set(drops).issubset(features))
        self.assertEqual(len(set(features) - set(drops)), 15)
        self.assertTrue(set(self.config["categorical_features"]).issubset(features))

    def test_temporal_split_is_ordered_and_disjoint(self):
        splits = self.config["split_years"]
        self.assertEqual(set(splits), {"train", "validation", "test"})
        years = [splits[name] for name in ["train", "validation", "test"]]
        self.assertTrue(all(years))
        flattened = [year for group in years for year in group]
        self.assertEqual(len(flattened), len(set(flattened)))
        self.assertLess(max(years[0]), min(years[1]))
        self.assertLess(max(years[1]), min(years[2]))
        self.assertEqual(self.config["target_rule"], "Profit < 0")
        self.assertEqual(self.config["target"], "IsLoss")
        self.assertEqual(self.config["feature_selection"]["dataset"], "validation")
        self.assertIsInstance(self.config["seed"], int)

    def test_installed_dependencies_match_shared_pins(self):
        count = 0
        for line in (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines():
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            match = re.fullmatch(r"([A-Za-z0-9_.-]+)==([^\s]+)", line.strip())
            self.assertIsNotNone(match, f"Dependency must use exact == pin: {line}")
            name, version = match.groups()
            self.assertEqual(importlib.metadata.version(name), version, name)
            count += 1
        self.assertGreater(count, 0)
        forwarding = [line.strip() for line in
                      (ROOT / "data_mining/requirements.txt").read_text().splitlines()
                      if line.strip() and not line.startswith("#")]
        self.assertEqual(forwarding, ["-r ../requirements.txt"])

    def test_delivered_split_row_ids_do_not_overlap(self):
        files = [ROOT / "dataset/splits" / f"{name}_row_ids.csv"
                 for name in ["train", "validation", "test"]]
        if not any(path.exists() for path in files):
            self.skipTest("Row ID split files have not been delivered yet")
        self.assertTrue(all(path.exists() for path in files), "Deliver all three split files")
        seen = set()
        for path in files:
            with path.open(encoding="utf-8-sig", newline="") as stream:
                reader = csv.DictReader(stream)
                self.assertEqual(reader.fieldnames, ["Row ID"])
                row_ids = [row["Row ID"].strip() for row in reader]
            self.assertTrue(row_ids, f"Empty split: {path.name}")
            self.assertTrue(all(row_ids), f"Missing Row ID in {path.name}")
            self.assertTrue(all(value.isdigit() and int(value) > 0 for value in row_ids))
            normalized = {int(value) for value in row_ids}
            self.assertEqual(len(row_ids), len(normalized), f"Duplicate Row ID: {path.name}")
            self.assertFalse(seen.intersection(normalized), "Row ID leaks across splits")
            seen.update(normalized)
