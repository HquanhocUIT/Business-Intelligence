# N10 submission manifest

The submission source is the single Business-Intelligence workspace. Paths below are relative to its root. Send each binary deliverable with its dependencies through the agreed course channel. The final reports and machine-local deliverables are excluded from Git.

| Artifact | Path | Owner | Submission and verification |
| --- | --- | --- | --- |
| Editable UIT report and matching PDF | `deliverables/report/Superstore_BI_Report_UIT_Final.docx` and `deliverables/report/Superstore_BI_Report_UIT_Final.pdf` | Nguyên and Quân | Required. Completed from Quân's original template and rendered in Word. |
| Base report | `docs/Superstore_BI_Report_UIT (1).docx` | Quân | Local source retained as provided. The final DOCX is the submission copy. |
| Original dataset | `dataset/raw/Superstore.csv` | Shared | Required. Verified SHA-256 `58fb59c63089e564d835e4aabe19d371757de1137a5bf1888243ae386c4b7a97`. |
| SQL Server warehouse | `deliverables/database/SuperstoreDW_Final.bak` | Nguyên | Include the existing backup and [restore handoff](../deliverables/database/RESTORE_AND_SSAS_HANDOFF.md). Live totals and backup digest rechecked. Receiver restore remains separate. |
| SSIS source and deployment | `deliverables/ssis/Superstore_ETL` and `deliverables/ssis/Superstore_ETL/bin/Development/Superstore_ETL.ispac` | Nguyên | Required. Source and output located. Use the connection managers and archived 15/15 acceptance. |
| Power BI report binary | `deliverables/powerbi/Superstore_BI.pbix` | Nguyên | Required. Desktop Save As and reopen verified at nine pages. |
| Editable Power BI | `deliverables/powerbi/Superstore_BI/Superstore_BI.pbip` | Nguyên | Send the shortcut together with `.Report` and `.SemanticModel`. Use the source for editing. |
| Data-mining source and dependencies | `data_mining/`, `config/experiment.json`, `dataset/splits/` and `requirements.txt` | Shared | Required. Keep the shared target, temporal splits and package pins. |
| KNN saved pipelines and row outputs | `deliverables/knn/20261213T193142_065850Z/` | Nguyên | Two pipeline files and two prediction CSVs. Exact replay verified per feature set. |
| ML report input | `deliverables/ml_integration/predictions.csv` and `deliverables/ml_integration/experiments.csv` | Nguyên | Required for PBIP/PBIX refresh. Verified 13,248 records, 3,312 RowIDs and four experiments. |
| SSAS project and processed cube | Teammate delivery | Quân | Required for group submission. Supply SSDT source, deployment settings and the processed Cube or restorable backup. Existing MDX screenshots remain citable. |
| Excel Pivot workbook | `Superstore_Excel_Pivot.xlsx`, teammate delivery | Quân | Required. Supply original workbook and the Cube connection/refresh details. Archived screenshots were checked at displayed precision. |
| Optional demonstration recording | Course submission channel if requested | Shared | Optional. Use the [demo and defense guide](N10_DEMO_DEFENSE_GUIDE.md). |

## Receiver setup

1. Restore the warehouse to an authorized SQL Server instance using the handoff instructions. Open the PBIX or the PBIP with both companion folders.
2. In Power BI Desktop go to **Home → Transform data → Edit parameters**. Set `WarehouseServer`, `WarehouseDatabase` and `MLArtifactFolder` for the receiver. Choose Windows Authentication and refresh. Keep the two ML CSVs together and allow the account to read the warehouse. Dashboards use historical test predictions.
3. Check Executive Overview shows 5,009 orders across all data. On Risk Analysis choose RF 16 for the default experiment. Check 3,312 test lines, 620 actual losses, 453 detected and 167 missed. Open the comparison tab to confirm four experiments.
4. For independent cross-tool verification process the correct SSAS Cube, refresh the three Pivot sheets, and compare annual, quarterly and monthly levels, Category × Region in 2017 and all-year Ship Mode against the Power BI views.

## Verification and preservation

- [Final system acceptance](../evidence/final/N10_Final_System_Acceptance.csv), [live PBIX DAX comparisons](../evidence/final/N10_PBIX_DAX_Regression.csv) and [Excel documentary comparisons](../evidence/final/N10_Excel_Documentary_Comparison.csv).
- [N9 acceptance](N9_ML_INTEGRATION.md) records the historical ML test scope. The final check preserves the 14 inherited PBIR warnings. Twelve are compact dropdown warnings and two are published schema URL availability issues.
- The report replaces three Contributor Notes, adds Section 3.3 and Appendices C and D, and updates Abstract, Introduction and Conclusion. A clarification in Section 3.2 records the preliminary Weekday decision and later validation ranking. Existing findings, images, tables, references, cover, watermark and appendices were retained. Captions and references were renumbered in document order and Word updated the TOC.
- Cross-tool execution against a live Superstore Sales Cube and the original workbook remains pending. The Excel documentary check includes 75 visible values and one value reported in the source layout table. This is independent of live workbook refresh.
