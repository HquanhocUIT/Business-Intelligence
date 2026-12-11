# N1 — Data Profiling

```text
=== N1 DATA PROFILING ===
Source: Superstore.csv
SHA256: 58fb59c63089e564d835e4aabe19d371757de1137a5bf1888243ae386c4b7a97
Encoding: cp1252; delimiter: comma; date: MM/dd/yyyy
Columns: 21
Rows read: 9994
Valid rows: 9994
Invalid rows (not written or deleted): 0
Order date range: 2014-01-03 to 2017-12-30
Ship date range: 2014-01-07 to 2018-01-05
Errors: 0; warnings: 0
Customer IDs with multiple mappings: 0
Order IDs overlapping splits: 0

METRICS (valid rows only):
Total Sales Lines: 9994 | expected 9994 | PASS
Total Orders: 5009 | expected 5009 | PASS
Unique Customers: 793 | expected 793 | PASS
Total Sales: 2297200.8603 | expected 2297200.8603 | PASS
Total Profit: 286397.0217 | expected 286397.0217 | PASS
Total Quantity: 37873 | expected 37873 | PASS
Loss Lines: 1871 | expected 1871 | PASS
Loss Rate (%): 18.72 | expected 18.72 | PASS
Profit Margin (%): 12.47 | expected 12.47 | PASS
Average Order Value: 458.6147 | expected 458.6147 | PASS
Average Discount (%): 15.62 | expected 15.62 | PASS
Product IDs with multiple mappings: 32 | expected 32 | PASS

ML SPLITS:
Train: 4095/4095 rows, 774/774 loss | PASS
Validation: 2587/2587 rows, 477/477 loss | PASS
Test: 3312/3312 rows, 620/620 loss | PASS

N1 STATUS: PASS
Product mapping conflicts are expected; use composite lookup and surrogate keys.
Review all errors/warnings before N2. No source data modified; no ML trained.
```

See dataset/profiling and dataset/quality_logs for detailed checks.
