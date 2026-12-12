# N2 — Data Dictionary & Star Schema

Project: BI Superstore | Nguyên & Quân  
Status: Implemented in SQL Server; read-only live verification on 2026-12-12.  
Basis: N1 profiling rerun PASS; live SQL catalog, counts and KPIs checked on 2026-12-12.

## 1. Source and grain

- Source: `dataset/raw/Superstore.csv`, cp1252, comma-delimited, date format `MM/dd/yyyy`.
- SHA256 reported by N1: `58fb59c63089e564d835e4aabe19d371757de1137a5bf1888243ae386c4b7a97`.
- 9,994 valid lines, 21 source columns; Order Date from 2014-01-03 to 2017-12-30; Ship Date from 2014-01-07 to 2018-01-05.
- Grain: one FactSales row per source Row ID (one order line, not one order).
- Implemented database: `SuperstoreDW`. Staging resides in schema `stg` within the same database; warehouse tables in `dbo`.
- Raw staging uses 21 nullable NVARCHAR(4000) columns plus identity StageRowKey; SSIS converts source DT_STR cp1252 to DT_WSTR(255) prior to typed validation. CSV remains unchanged. Keep Unicode strings in the DW. Column types below match the implemented schema.

## 2. Star schema

```mermaid
erDiagram
    DimDate ||--o{ FactSales : DateKey
    DimProduct ||--o{ FactSales : ProductKey
    DimCustomer ||--o{ FactSales : CustomerKey
    DimGeography ||--o{ FactSales : GeographyKey
    DimShipMode ||--o{ FactSales : ShipModeKey
    DimDiscount ||--o{ FactSales : DiscountKey
```

All warehouse attributes below are NOT NULL for valid records; unexpected missing mandatory fields or conversion/lookup failures go to the error log. Staging raw values may be NULL. Do not convert missing Profit to zero.

| Table | Column | SQL Server type | Key / meaning |
|---|---|---|---|
| FactSales | SalesLineKey | INT IDENTITY | PK |
| FactSales | RowID | INT | UNIQUE; source lineage |
| FactSales | OrderID | NVARCHAR(30) | Degenerate dimension; distinct order count |
| FactSales | DateKey | INT | FK DimDate |
| FactSales | ProductKey | INT | FK DimProduct |
| FactSales | CustomerKey | INT | FK DimCustomer |
| FactSales | GeographyKey | INT | FK DimGeography |
| FactSales | ShipModeKey | INT | FK DimShipMode |
| FactSales | DiscountKey | INT | FK DimDiscount |
| FactSales | Sales | DECIMAL(19,4) | Additive sales amount |
| FactSales | Profit | DECIMAL(19,4) | Additive profit, negative valid |
| FactSales | Quantity | INT | Additive quantity |
| FactSales | Discount | DECIMAL(5,2) | Fraction, nonadditive |
| FactSales | IsLoss | TINYINT | 1 if Profit < 0 else 0 |
| DimDate | DateKey | INT | PK; proposed deterministic YYYYMMDD |
| DimDate | FullDate | DATE | UNIQUE; Order Date |
| DimDate | Year | SMALLINT | Calendar year |
| DimDate | Quarter | TINYINT | 1–4 |
| DimDate | Month | TINYINT | 1–12 |
| DimDate | Day | TINYINT | 1–31 |
| DimDate | YearQuarter | INT | YYYYQ, e.g. 20171 |
| DimDate | YearMonth | INT | YYYYMM, e.g. 201701 |
| DimProduct | ProductKey | INT IDENTITY | PK |
| DimProduct | ProductID | NVARCHAR(30) | Original product code; not unique alone |
| DimProduct | ProductName | NVARCHAR(255) | Product label |
| DimProduct | Category | NVARCHAR(50) | Product category |
| DimProduct | SubCategory | NVARCHAR(50) | Product subcategory |
| DimCustomer | CustomerKey | INT IDENTITY | PK |
| DimCustomer | CustomerID | NVARCHAR(30) | UNIQUE business ID after validation |
| DimCustomer | CustomerName | NVARCHAR(200) | Customer name |
| DimCustomer | Segment | NVARCHAR(50) | Customer segment |
| DimGeography | GeographyKey | INT IDENTITY | PK |
| DimGeography | Country | NVARCHAR(100) | Country |
| DimGeography | Region | NVARCHAR(50) | Region |
| DimGeography | State | NVARCHAR(100) | State |
| DimGeography | City | NVARCHAR(150) | City |
| DimShipMode | ShipModeKey | INT IDENTITY | PK |
| DimShipMode | ShipMode | NVARCHAR(50) | UNIQUE shipping method |
| DimDiscount | DiscountKey | INT IDENTITY | PK |
| DimDiscount | Discount | DECIMAL(5,2) | UNIQUE exact discount level |
| DimDiscount | DiscountGroup | NVARCHAR(30) | Discount group label |
| DimDiscount | DiscountGroupSort | TINYINT | Display order 1–4 |

## 3. Source data dictionary (all 21 columns)

Raw values are retained in staging regardless of whether loaded into the warehouse. Required means required for the proposed DW mapping or validation.

| CSV source | Target | Typed representation | Rule / reason |
|---|---|---|---|
| Row ID | FactSales.RowID | INT | Required, unique; traceability and ML output join |
| Order ID | FactSales.OrderID | NVARCHAR(30) | Required; distinct count, not unique per fact row |
| Order Date | DimDate.FullDate → FactSales.DateKey | DATE | Required; main time axis, style 101 for conversion |
| Ship Date | Staging only | DATE | Validate date and chronology; no shipping-date analysis required |
| Ship Mode | DimShipMode.ShipMode | NVARCHAR(50) | Required; Q10 and ML |
| Customer ID | DimCustomer.CustomerID | NVARCHAR(30) | Required; unique dimension business key |
| Customer Name | DimCustomer.CustomerName | NVARCHAR(200) | Required for dimension contract; excluded from ML |
| Segment | DimCustomer.Segment | NVARCHAR(50) | Required; Q9 and ML |
| Country | DimGeography.Country | NVARCHAR(100) | Required; geography key |
| City | DimGeography.City | NVARCHAR(150) | Required; geography key and ML |
| State | DimGeography.State | NVARCHAR(100) | Required; Q4 and ML |
| Postal Code | Staging / original CSV for ML | NVARCHAR(20) | Preserve text, leading zeros and original values; not used in DW geography grain |
| Region | DimGeography.Region | NVARCHAR(50) | Required; Q3 and ML |
| Product ID | DimProduct.ProductID | NVARCHAR(30) | Required; component of composite lookup key |
| Category | DimProduct.Category | NVARCHAR(50) | Required; Q5/Q8 and ML |
| Sub-Category | DimProduct.SubCategory | NVARCHAR(50) | Required; Q6 and ML |
| Product Name | DimProduct.ProductName | NVARCHAR(255) | Required; composite lookup and ML |
| Sales | FactSales.Sales | DECIMAL(19,4) | Required; additive, verify conversion does not alter source precision |
| Quantity | FactSales.Quantity | INT | Required; positive integer |
| Discount | FactSales.Discount, DimDiscount.Discount | DECIMAL(5,2) | Required; fraction 0–1; verify source scale before loading |
| Profit | FactSales.Profit | DECIMAL(19,4) | Required; negative valid; derive IsLoss only after validation |

Derived attributes: DateKey = YYYYMMDD; Year, Quarter, Month, Day, YearQuarter and YearMonth from Order Date; IsLoss = 1 if Profit < 0, otherwise 0 for valid non-null Profit; DiscountGroup and DiscountGroupSort from exact discount value.

## 4. Lookup contract

| Dimension | Business lookup / unique constraint |
|---|---|
| DimDate | FullDate |
| DimProduct | ProductID + ProductName + Category + SubCategory |
| DimCustomer | CustomerID (verify exactly one mapping, N1 reports zero conflicts) |
| DimGeography | Country + Region + State + City |
| DimShipMode | ShipMode |
| DimDiscount | Discount |

- Product ID has 32 multi-mapping conflicts in N1. Do not delete or merge them by ProductID alone.
- Use consistent text comparison and normalization for dimension creation and fact lookup; test actual source for collation or whitespace collisions before applying uniqueness constraints. Do not silently merge source values.
- Each valid source row must resolve to exactly one dimension member in each lookup.
- Check that the FactSales.Discount value matches the associated DimDiscount.Discount.
- Use six FK constraints and a UNIQUE constraint on FactSales.RowID.

Discount groups:

| Group | Range (fraction) | Sort |
|---|---|---:|
| 0% | = 0 | 1 |
| (0%, 20%] | > 0 and <= 0.20 | 2 |
| (20%, 40%] | > 0.20 and <= 0.40 | 3 |
| > 40% | > 0.40 and <= 1 | 4 |

## 5. SSAS / Power BI agreement

- Date hierarchy Year → Quarter → Month → Day: use YearQuarter, YearMonth and DateKey for unique members; friendly captions may be created from these keys.
- Product hierarchy Category → SubCategory → Product: use Category + SubCategory for subcategory membership and ProductKey at product level.
- Geography hierarchy Region → State → City: key state/city with their parent attributes, not city name alone. Country is retained.
- Distinct orders: OrderID. Distinct customers: CustomerID business semantics. Since N1 reports one mapping per CustomerID and DimCustomer enforces uniqueness, distinct CustomerKey on FactSales is equivalent. If Quân needs a physical CustomerID fact measure source, expose CustomerID in an SSAS Data Source View named query joining DimCustomer, without changing fact grain.
- Use SUM for Sales, Profit, Quantity, IsLoss; count fact lines; do not sum Discount or ratios. Average Discount is line-weighted arithmetic mean (SUM Discount / fact count).
- Loss Rate = SUM(IsLoss) / fact count; Profit Margin = SUM(Profit) / SUM(Sales); Average Order Value = SUM(Sales) / distinct OrderID. Return blank for zero denominator. Compare monetary totals at four decimals; display percentages at two decimals.
- Power BI source remains pending lecturer confirmation (cube vs DW Import).

## 6. Full refresh and handoff

- Stage all 21 original columns; validate and log rejected rows. Load dimensions before FactSales. Clear fact before clearing dimensions in a full refresh, respecting FK constraints. Do not assume TRUNCATE on referenced dimensions will work even when fact is empty; use DELETE where FK restrictions apply.
- Keep refresh transactional for warehouse publishing where feasible; avoid handing off partially loaded data. Reprocess cube after any rebuild because dimension surrogate keys can change. Do not promise stable surrogate keys across refreshes; use RowID for cross-run ML traceability.
- Two runs on unchanged CSV must agree on accepted/rejected counts, unique RowID and aggregate measures. Raw row count = loaded fact rows + rejected source rows (count each rejected row once, even if multiple error reasons).
- Send Quân this contract now. Actual `.bak`, DDL, ETL project and SQL reconciliation results follow after N3–N5.

## 7. N1 expected/observed acceptance values

From Nguyên's terminal log, now independently reproduced by profiling and live SQL checks:

| Metric | Value |
|---|---:|
| Sales lines | 9994 |
| Orders | 5009 |
| Customers | 793 |
| Sales | 2297200.8603 |
| Profit | 286397.0217 |
| Quantity | 37873 |
| Loss lines | 1871 |
| Loss rate | 18.72% |
| Profit margin | 12.47% |
| AOV | 458.6147 |
| Average discount | 15.62% |
| Train / Validation / Test | 4095 / 2587 / 3312 |
| Loss lines by split | 774 / 477 / 620 |

Implemented counts: FactSales 9994, DimDate 1458, DimProduct 1894, DimCustomer 793, DimGeography 604, DimShipMode 4, DimDiscount 12. Six enabled/trusted fact FKs. BIN2 collation. ETL trims lookup text and retains existing dimension keys. See docs/handover.md for delivery and receiver instructions.
