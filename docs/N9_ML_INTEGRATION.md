# N9 — So sánh mô hình và phân tích rủi ro trên Power BI

N9 đánh giá khả năng nhận diện dòng bán hàng có lỗ và đưa kết quả lịch sử vào Power BI. Grain đánh giá là một dòng bán hàng. Lớp dương là IsLoss = 1 khi Profit < 0. [Hướng dẫn bảo vệ](N9_ML_INTEGRATION_DEFENSE_GUIDE.md)

## Hợp đồng và phương pháp

Nguồn Superstore gồm 9.994 dòng, 21 cột, 5.009 đơn, 793 khách và 1.871 dòng lỗ. SHA-256 là 58fb59c63089e564d835e4aabe19d371757de1137a5bf1888243ae386c4b7a97. Train 2014–2015 có 4.095 dòng và 774 dòng lỗ. Validation 2016 có 2.587 dòng và 477 dòng lỗ. Test 2017 có 3.312 dòng và 620 dòng lỗ. Hai danh sách RowID và OrderID không giao nhau giữa các tập. Refit cuối có 6.682 dòng từ 2014–2016.

Bộ 16 gồm Sales, Quantity, Discount, Year, Quarter, Month, Weekday, Category, Sub-Category, Product Name, Segment, Ship Mode, City, State, Postal Code và Region. Bộ 15 bỏ Weekday theo hợp đồng của Quân. Permutation importance trên validation là minh chứng về độ nhạy của RF theo từng trường. Bỏ Weekday là cấu hình đã thống nhất từ thử sơ bộ, không phải kết luận kiểm định nhân quả.

Sales sau giảm giá và Ship Mode được giả định có ở lúc đặt hàng. Profit chỉ dùng tạo nhãn, cùng với việc loại định danh và thông tin giao hàng thực tế khỏi X. Hai pipeline dùng median/mode và one-hot; KNN thêm StandardScaler. KNN 15 dùng K=7, KNN 16 dùng K=5. Cả hai dùng Manhattan và trọng số nghịch đảo khoảng cách. N8 replay đúng toàn bộ điểm và nhãn của hai file gốc. N9 refit đúng Random Forest của Quân với 100 cây, seed 42, max_depth=None và min_samples_leaf=1 vì N8 chỉ có metrics tổng hợp RF. Các kết quả test chung của RF khớp bản lưu của Quân. Cả hai mô hình gắn nhãn lỗ khi score > 0,50, hòa về lớp 0. KNN dùng trọng số phiếu lớp dương; RF dùng predict của tập cây và kiểm tra lại theo predict_proba.

## Kết quả

| Validation 2016 | Accuracy | Precision | Recall | F1 | ROC-AUC | AP |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| KNN 15 | 93,93% | 93,72% | 71,91% | 81,38% | 95,38% | 89,27% |
| KNN 16 | 93,62% | 90,21% | 73,38% | 80,92% | 94,41% | 87,40% |
| RF 15 | 94,82% | 96,23% | 74,84% | 84,20% | 97,29% | 91,42% |
| **RF 16** | **94,86%** | **96,49%** | **74,84%** | **84,30%** | **97,19%** | **91,70%** |

| Test 2017 | Accuracy | Precision | Recall | F1 | ROC-AUC | AP | Specificity | TN | FP | FN | TP |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| KNN 15 | 94,08% | 93,44% | 73,55% | 82,31% | 96,19% | 90,22% | 98,81% | 2.660 | 32 | 164 | 456 |
| KNN 16 | 93,81% | 92,09% | 73,23% | 81,58% | 94,36% | 87,78% | 98,55% | 2.653 | 39 | 166 | 454 |
| RF 15 | 94,54% | 97,61% | 72,58% | 83,26% | 98,60% | 94,79% | 99,59% | 2.681 | 11 | 170 | 450 |
| RF 16 | 94,60% | 97,42% | 73,06% | 83,50% | 98,43% | 94,38% | 99,55% | 2.680 | 12 | 167 | 453 |
| Baseline lớp 0 | 81,28% | 0% | 0% | 0% | 50,00% | 18,72% | 100% | 2.692 | 0 | 620 | 0 |

Chọn **RF 16** theo F1 lớp lỗ trên validation, rồi Recall, Precision và ExperimentID khi hòa. Thứ hạng quan sát theo F1 test là RF 16, RF 15, KNN 15, KNN 16. RF 16 có ít false alert hơn KNN 15 (12 so với 32) nhưng phát hiện ít hơn 3 dòng lỗ. RF 15 có ROC-AUC và AP test cao nhất. Các chênh lệch này mô tả bốn thí nghiệm lịch sử trên cùng quần thể, không chứng minh ưu thế thống kê.

So sánh 15 trừ 16 theo điểm phần trăm test. KNN có ΔAccuracy +0,27, ΔPrecision +1,35, ΔRecall +0,32, ΔF1 +0,73, ΔROC-AUC +1,83 và ΔAP +2,43, đồng thời giảm 7 FP và 2 FN. RF có ΔAccuracy −0,06, ΔPrecision +0,19, ΔRecall −0,48, ΔF1 −0,25, ΔROC-AUC +0,17 và ΔAP +0,41, đồng thời giảm 1 FP và tăng 3 FN. K của KNN thay đổi nên đây là so sánh cấu hình hoàn chỉnh. Encoded dimension khi refit là 2.909/2.910. Runtime và kích thước artifact được ghi trong CSV. KNN dùng số đo từ N8; RF dùng lượt N9 gồm predict và predict_proba. Hai phép đo không phải benchmark công bằng về tốc độ.

| Cặp cùng bộ biến | Cả hai đúng | Cả hai sai | Chỉ KNN đúng | Chỉ RF đúng | Cả hai phát hiện lỗ | Chỉ KNN phát hiện | Chỉ RF phát hiện | Cả hai bỏ sót |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 15 | 3.095 | 160 | 21 | 36 | 439 | 17 | 11 | 153 |
| 16 | 3.081 | 153 | 26 | 52 | 432 | 22 | 21 | 145 |

Ghép một-một bằng RowID và đối chiếu cùng nhãn. Bỏ sót lỗ là hàng cần lưu ý khi thiết kế quy trình rà soát. False positive tạo thêm công việc kiểm tra. Test 2017 từng được xem trong thử sơ bộ của dự án và nằm ngoài fit/tuning cuối. Điểm mô hình chưa hiệu chuẩn, dự báo lịch sử không phản ánh chi phí can thiệp hay khoản lỗ tránh được. Đây là trang phân tích dự đoán lịch sử. [Kết quả đầy đủ](../evidence/ml_integration/N9_01_Model_Comparison.csv) · [Ma trận lỗi](../evidence/ml_integration/N9_03_Confusion_Matrix_Comparison.png) · [ROC và PR](../evidence/ml_integration/N9_04_ROC_and_Precision_Recall.png)

## Đầu ra và mô hình Power BI

`deliverables/ml_integration/` là nơi duy nhất chứa predictions.csv, experiments.csv, hai rf_test_predictions_features_*.csv, alignment.csv, paired_errors.csv và comparison_run.json. Prediction table có 13.248 dòng, 3.312 RowID duy nhất. Khóa ghép là (ExperimentID, RowID). Các cột định danh và phạm vi gồm RowID, ExperimentID, Model, FeatureSet và DatasetSplit. Các cột kết quả gồm ActualIsLoss, PredictedIsLoss, LossScore, DecisionThreshold, ActualClass, PredictedClass, Outcome, IsCorrect và bốn cờ TN/FP/FN/TP. Mỗi dòng chỉ có đúng một cờ. CSV từng dòng và model nằm trong khu vực cục bộ Git bỏ qua.

Model Import đọc CSV qua tham số MLArtifactFolder. Khi chuyển máy, đặt tham số bằng đường dẫn thư mục đầu ra trên máy người nhận. Hai quan hệ lọc một chiều ở grain 1–n là FactSales[RowID] → MLPredictions[RowID] và DimMLExperiment[ExperimentID] → MLPredictions[ExperimentID]. Dimension cũ đi qua FactSales đến dự đoán. Lọc thí nghiệm không lọc ngược doanh thu và lợi nhuận. Dùng ML Test Sales Lines để đếm RowID distinct hoặc ML Prediction Count để đếm bản dự đoán. Confusion matrix và metrics rủi ro yêu cầu đúng một thí nghiệm. Rate có mẫu số bằng 0 trả BLANK. ROC-AUC/AP từ DimMLExperiment là số toàn tập. Slicer kho không tính lại các chỉ số đó.

Trang 06 có bộ chọn thí nghiệm mặc định RF 16, Category, Region, DiscountGroup và Outcome, KPI, matrix theo Actual × Predicted, phân tích sản phẩm/chiết khấu và bảng dòng chi tiết. Trang 07 có bảng test, bảng validation, F1 hai tập, so sánh precision/recall và FN/FP. Executive Overview là đích mở cấu hình trong pages.json.

## Tái lập

```powershell
$py = '.\.venv\Scripts\python.exe'
& $py -m data_mining.src.integration.compare
# Đóng Desktop sạch hoặc xác nhận file không có thay đổi chưa lưu trước khi áp dụng
& $py -m data_mining.src.integration.author_model
& $py -m data_mining.src.integration.author_report
# Mở PBIP, Refresh trong Desktop, rồi chạy kiểm tra trên model đã nạp
& $py -m data_mining.src.integration.validate_powerbi --server '.\HOANGNGUYEN'
& $py -m unittest discover -s tests
```

Trình sinh PBIP dùng lại các visual mẫu N7. PBIP/PBIX production nằm trong deliverables/powerbi. Bản khôi phục trước N9 gồm PBIP, PBIX và manifest SHA-256 ở .tmp/n9-prechange. Đối soát Excel Pivot và SSAS Superstore trực tiếp vẫn PENDING.

## Biên bản nghiệm thu

| Phạm vi | Trạng thái | Bằng chứng |
| --- | --- | --- |
| N9.1 Workspace và đồng bộ | PASS | Một worktree, feature/ml-integration từ origin/dev, stash cũ đã đối chiếu PR #23. |
| N9.2 RF và replay KNN | PASS | Hai RF export, metadata chuẩn và đối soát hai model N8. |
| N9.3–N9.5 So sánh, biến và xuất dữ liệu | PASS | Bốn cấu hình, 13.248 dòng hợp lệ, kết quả ghép cặp. |
| N9.6–N9.7 Model và trang | PENDING | TMDL, quan hệ và 9 trang mở trong Desktop. Cần nghiệm thu sau Refresh và xác nhận tương tác thật. |
| PBIR | PASS | Bổ sung khai báo schema Microsoft cho shortcut PBIP version 1.0 và definition.pbir version 4.0. Validator có 0 lỗi. |
| N9.8 Automated tests và BI | PASS | 31 unit tests, pip check và compileall. DAX hồi quy N6/N7 khớp 1.239 trường đã lưu trên model Desktop mở N9. |
| DAX ML, PBIX và Git | PENDING | Hai bảng mới chờ Refresh, xác minh, Save As và reopen trước khi đủ điều kiện merge. |

Hai file metadata thiếu schema là Superstore_BI.pbip và Superstore_BI.Report/definition.pbir. Bổ sung URI đúng loại mà giữ nguyên artifact/path và phiên bản. Các cảnh báo cũ gồm 12 slicer dropdown N7 nhỏ hơn mức heuristic và 2 nhóm schema do Desktop phát sinh chưa tải được. Minh chứng migration đã thấy slicer N7 hiển thị. Các định nghĩa Executive Overview và visual N7 được giữ. [Microsoft Learn PBIP](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-overview) · [Microsoft Learn definition.pbir](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-report)

### ?nh ki?m tra c?n ch? Refresh

| ?ng d?ng v? trang | B? l?c | Gi? tr? ki?m tra | T?p minh ch?ng |
| --- | --- | --- | --- |
| Desktop Bridge, 06 Loss Prediction & Risk Analysis | Random Forest 16, m?i nh?m | 3.312 d?ng, 620 l?, 465 g?n c?, 453 ph?t hi?n, 167 b? s?t | N9_09_Loss_Prediction_Risk_Analysis.png |
| Desktop Bridge, 07 Machine Learning Comparison | To?n t?p, kh?ng l?c | B?n c?u h?nh; RF 16 c? F1 validation 84,30% v? test 83,50% | N9_10_Machine_Learning_Comparison.png |
| Power BI Desktop, 06 | RF 16, Category Furniture | KPI v? ma tr?n kh?p ng? c?nh Furniture trong bi?n b?n Python?DAX | N9_11_Risk_Analysis_Filtered.png |
| Power BI Desktop, 06 | KNN 15, m?i nh?m | 3.312 d?ng, 620 l?, 488 g?n c?, 456 ph?t hi?n, 164 b? s?t | N9_12_Model_Switch_Validation.png |

L?u ?nh ?? ki?m tra v?o evidence/ml_integration/. Gi? con tr? ngo?i v?ng ?nh. Kh?i ph?c RF 16 v? c?c b? l?c warehouse v? All, r?i v? Executive Overview tr??c khi l?u b?n n?p.
