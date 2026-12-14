# Superstore Retail Analytics

**Sales performance, profitability, and loss-risk analysis**

A two-person academic case study investigating where retail revenue translates into profit, which sales lines incur losses, and how reporting can support a review of discount policies. The planned solution connects business questions and shared KPI definitions with a SQL Server data warehouse, BI reporting, and Python classification models.

**Status: In development.** N0-N4 warehouse/SSIS work is completed with manual evidence and live read-only validation; N5 backup is checksum-verified. See [handover](docs/handover.md) for delivery, evidence boundaries and receiver restore steps. The repository currently provides the project structure, experiment configuration, collaboration standards, and automated quality checks. Local database, SSIS, Power BI and KNN deliverables live under the ignored deliverables/ directory in the same workspace. The [N6 model and validation guide](docs/N6_POWER_BI.md) records the verified Import model, DAX and reconciliation. The [N7 dashboard and validation guide](docs/N7_POWER_BI.md) records five analytical pages, ten verified business questions, and SQL–DAX comparisons. Full Excel and live SSAS comparisons remain pending. Random Forest and feature-selection results are versioned. The [N8 KNN report](docs/N8_KNN.md) records the temporal experiments, evaluation, and prediction handoff. The [N9 integration report](docs/N9_ML_INTEGRATION.md) documents the four-experiment comparison and Desktop acceptance status.

[Business questions](#business-questions-and-decision-context) · [Architecture](#planned-architecture) · [Dataset](#dataset-and-analytical-grain) · [Getting started](#getting-started) · [Team](#team-and-ownership)

## Business questions and decision context

Revenue alone does not explain profitability. This project examines performance across time, products, customer segments, geography, shipping methods, and discount bands. The intended audience is retail managers reviewing sales performance and potentially unprofitable transactions.

| Business question                                                 | Measures and analytical context                                               | Intended decision support                                      |
| ----------------------------------------------------------------- | ----------------------------------------------------------------------------- | -------------------------------------------------------------- |
| When are sales and profit strongest?                              | Sales by YearMonth; profit by YearQuarter                                     | Compare seasonal performance and planning periods              |
| Which categories warrant further investigation?                   | Sales, profit margin, loss rate, and sales-line count by category/subcategory | Prioritize product groups for margin review                    |
| How do losses vary with discounts?                                | Loss rate and volume by discount band; profit within Furniture                | Identify discount bands for policy review                      |
| How does performance differ across customer segments and regions? | Profit by segment; margin by region; loss lines by state                      | Compare the contribution and risk profile of business segments |
| Which shipping methods serve the most orders?                     | Distinct Order ID by Ship Mode                                                | Describe the order fulfillment mix                             |

These questions define the analysis scope, rather than completed findings. Discount-related comparisons will describe associations; they will not establish a causal effect of discounting on profit.

The business analysis approach follows **question → KPI definition → dimensions and filters → evidence → recommendation**. The [project rules](project_rules.md) define the ten reporting questions, while the [acceptance checklist](docs/acceptance_checklist.md) records what must be demonstrated before delivery.

## Planned architecture

```mermaid
flowchart LR
    A[Sample Superstore CSV] --> B[SSIS: staging and full refresh]
    B --> C[SQL Server: star schema]
    C --> D[SSAS Multidimensional and MDX]
    C --> E[Power BI reporting]
    D --> F[Excel Pivot analysis]
    A --> G[Python: shared features and temporal splits]
    G --> H[Baseline, KNN and Random Forest]
```

The warehouse will use one `FactSales` table and six dimensions: Date, Product, Customer, Geography, Ship Mode, and Discount. SQL Server, SSAS, MDX, Power BI, and Excel results will be reconciled under identical filters. The final Power BI connection source is subject to course requirements.

| Workstream                        | Scope                                                                     | Current state                                                       |
| --------------------------------- | ------------------------------------------------------------------------- | ------------------------------------------------------------------- |
| Business analysis                 | Reporting questions, KPI definitions, ownership, acceptance criteria      | Documented                                                          |
| Data engineering and BI           | Profiling, dimensional modeling, SSIS, SSAS, MDX, Power BI, Excel         | N0–N7 warehouse, Power BI model and dashboards verified locally. Excel and live SSAS comparisons pending                            |
| Data analysis and modeling        | Shared features, temporal evaluation, baseline, KNN/RF comparison         | N8 KNN and majority baseline verified; RF and feature-selection code/results present |
| Reproducibility and collaboration | Python version, pinned dependencies, CI, PR standards, protected branches | Established; see [Git workflow](docs/git_workflow.md)               |

## Dataset and analytical grain

The project uses the Sample Superstore retail dataset. The following descriptive snapshot was checked against the local source CSV:

| Attribute          | Value                          |
| ------------------ | ------------------------------ |
| Sales lines        | 9,994                          |
| Source columns     | 21                             |
| Distinct orders    | 5,009                          |
| Distinct customers | 793                            |
| Order date range   | 2014-01-03 to 2017-12-30       |
| Analytical grain   | One sales line within an order |

`Row ID` identifies a sales line; `Order ID` can appear on multiple lines. Order counts therefore use distinct Order IDs. Postal codes and business identifiers remain strings. The original CSV is preserved unchanged, read with `cp1252` encoding, and dates are parsed as `MM/dd/yyyy`.

The source CSV is versioned at [dataset/raw/Superstore.csv](dataset/raw/Superstore.csv), so both contributors use the same input after cloning the repository. Its SHA-256 is `58fb59c63089e564d835e4aabe19d371757de1137a5bf1888243ae386c4b7a97` for the snapshot above. Git preserves the original raw-file bytes. This file-level check does not replace profiling or reconciliation of the eventual warehouse and reports.

## Shared KPI definitions

| KPI                        | Definition                            |
| -------------------------- | ------------------------------------- |
| Total Sales / Total Profit | Sum of Sales / sum of Profit          |
| Total Orders               | Distinct count of Order ID            |
| Profit Margin              | Total Profit / Total Sales            |
| Loss Lines                 | Number of sales lines with Profit < 0 |
| Loss Rate                  | Loss Lines / Total Sales Lines        |
| Average Order Value        | Total Sales / Total Orders            |

Ratios are calculated from aggregated values within the selected filter context. A zero denominator returns a blank result. Cross-tool reconciliation uses four decimal places for monetary values and two decimal places for displayed percentages. Definitions and additional measures are maintained in [project_rules.md](project_rules.md); measured results belong in [the reconciliation table](docs/reconciliation.csv).

## Planned loss-risk classification

The modeling task is to classify whether an individual sales line is likely to incur a loss at order time: `IsLoss = 1` when `Profit < 0`.

- **Comparison:** majority-class baseline, KNN, and Random Forest, with 16-feature and 15-feature variants.
- **Temporal split:** train on 2014–2015, validate on 2016, and test on 2017. Both models share the same Row IDs.
- **Leakage control:** exclude Profit, the target, identifiers, customer names, and actual shipping dates from the inputs. Fit preprocessing on training data during model selection.
- **Feature selection:** permutation importance on validation data, scored by F1 for the loss class. The preliminary 15-feature configuration removes Weekday and requires supporting experiment evidence.
- **Evaluation:** confusion matrix, Accuracy, Precision, Recall, and F1 for the loss class; save parameters, seed, dependency versions, and input-data identity for each run.

The configuration is recorded in [config/experiment.json](config/experiment.json). Sales is included under the assumption that its post-discount value is available at order time. The 2017 test set was viewed during preliminary exploration; the final report must disclose that limitation. No final model-performance claims are made at this stage.

## Repository guide

```text
dataset/        Raw and processed data, features, split Row IDs, profiling, and quality logs
data_mining/    Shared Python code, baseline, feature selection, KNN/RF, models, and results
evidence/       Screenshots and demonstrations from SSIS, SSAS, MDX, Power BI, and Excel
config/         Shared experiment configuration
docs/           Project plan, acceptance criteria, handover records, and reconciliation
scripts/        PR validation and repository administration
tests/          Configuration, dependency, ML runtime, and PR validation tests
.github/        CI workflows, PR template, and branch protection definitions
```

BI work is performed in its respective desktop applications. Original projects, database/cube backups, and final reports are handed over through the locations recorded in [docs/handover.md](docs/handover.md). The `evidence/` directories will contain screenshots when those deliverables are available.

## Getting started

Requirements: Git and Python **3.11 x64**. The commands below use Windows PowerShell:

```powershell
git clone https://github.com/HquanhocUIT/Business-Intelligence.git BI_Superstore
cd BI_Superstore
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Select `.venv\Scripts\python.exe` as the VS Code interpreter. If the `py` launcher is unavailable, use the path to the Python 3.11 executable to create the environment. Contributors use the same Python patch version and the root [requirements.txt](requirements.txt). SQL Server, SSIS, SSAS, Power BI, and Excel are installed separately; record their versions in [docs/tool_versions.md](docs/tool_versions.md).

Random Forest and feature-selection entry points are in data_mining/src. Use the [N8 run commands](docs/N8_KNN.md#bàn-giao-và-tái-lập) to tune, refit, evaluate and export KNN predictions to a local folder. The local SSDT solution and deployment package are listed in [handover](docs/handover.md). The tests validate the shared configuration, installed dependencies, synthetic ML runtime, and PR standards. Delivered Row ID split files are checked for overlap; passing CI does not establish accuracy on Superstore data or validate the BI deliverables.

## Team and ownership

| Contributor                         | Assigned responsibilities                                                                                  |
| ----------------------------------- | ---------------------------------------------------------------------------------------------------------- |
| **Quân — 24521446@gm.uit.edu.vn**   | SSAS Multidimensional, MDX, Excel Pivot, feature selection, Random Forest, and repository quality controls |
| **Nguyên - 24521171@gm.uit.edu.vn** | Data profiling, star schema, SQL Server warehouse, SSIS, Power BI, and KNN                                 |
| **Shared**                          | KPI alignment, baseline, reconciliation, cross-checking, documentation, and final report                   |

The table records ownership, not completion. Implementation evidence and handover confirmation will be added as work progresses.

Contributions follow **feature branch → dev → main**. PRs require no reviewer approval; they can be merged after the required checks pass, the branch is up to date, and any discussions are resolved. Only `HquanhocUIT` opens and merges release PRs from `dev` to `main`. Required checks are `CI`, `PR policy`, and `PR format`. PR descriptions use **1. Vấn đề / 2. Sửa / 3. Minh chứng**. See the [Git workflow and PR examples](docs/git_workflow.md) for the full process.
