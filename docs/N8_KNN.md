# N8 — KNN phát hiện dòng bán hàng có nguy cơ lỗ

N8 gắn cờ một dòng chi tiết bán hàng khi tỷ trọng phiếu lớp lỗ lớn hơn 0,50. Nhãn dương là IsLoss = 1 khi Profit < 0. Mục tiêu là hỗ trợ rà soát rủi ro tại thời điểm đặt hàng. Lần chạy lưu trong Git thực hiện ngày 14/12/2026 giờ Việt Nam. [Số liệu chạy thực tế](../data_mining/results/knn/20261213T193142_065850Z) · [Hướng dẫn bảo vệ](N8_KNN_DEFENSE_GUIDE.md)

## Kiểm toán hợp đồng Random Forest

| Nội dung | Hiện trạng trong mã của Quân |
| --- | --- |
| Nguồn, grain và nhãn | Loader chung đọc Superstore.csv bằng cp1252, parse ngày theo tháng/ngày/năm, giữ Postal Code dạng chuỗi, suy ra 4 biến lịch từ Order Date và tạo y từ Profit < 0. SHA-256 trong file chạy RF và ranking trùng với CSV N8. Ba CSV Row ID xác định cùng quần thể 2014–2015, 2016 và 2017. |
| Đặc trưng và thời điểm | Hai bộ 16/15 biến từ cấu hình chung và giả định Sales sau chiết khấu có sẵn lúc đặt hàng. Profit và các định danh bị loại khỏi X. |
| Preprocessing | Median cho biến số, most frequent cho biến phân loại, OneHotEncoder bỏ qua danh mục chưa thấy. RF giữ thang đo gốc của biến số. N8 giữ chính sách impute và encoding, thêm StandardScaler. |
| Mô hình và tuning | 100 cây, seed 42. Script validation thử max_depth ∈ {None, 20}, min_samples_leaf ∈ {1, 2} cho từng bộ. Chọn F1 lớp 1, nếu hòa lấy cấu hình xuất hiện đầu tiên. Lần chạy lại validation xác nhận None/1 đứng đầu ở cả hai bộ. |
| Feature Selection | Fit RF trên Train, permutation importance trên Validation 2016 với F1 lớp lỗ, 5 lần xáo mỗi biến, seed 42. Ranking đã lưu ghi Weekday giảm F1 trung bình 0,000550. Year bằng 0 vì validation chỉ có một năm, Quarter và Month có điểm trung bình âm. Việc bỏ Weekday là hợp đồng từ thử sơ bộ. Ranking hiện có mô tả độ nhạy trên validation và không tự suy ra bộ 15 biến. |
| Đánh giá cuối | Script test cố định None/1 theo mã nguồn, refit trên 2014–2016 và dùng mặc định predict của RF, tương đương ngưỡng nhị phân 0,50 với hòa về lớp 0. Dữ liệu thực nghiệm lưu Accuracy, Precision, Recall, F1 lớp 1 và TN/FP/FN/TP theo lớp [0, 1]. |
| Hạn chế và đầu ra | Script test RF dùng tham số viết trực tiếp, nên cần đối chiếu với validation khi tái lập. Lần kiểm tra N8 cho kết quả khớp. RF hiện chỉ lưu metrics.csv và run.json, chưa có CSV dự đoán theo RowID, điểm ROC/AP hoặc file mô hình. N8 giữ định nghĩa metrics chung và công bố schema dự đoán cho bàn giao. |

[Mã Random Forest](../data_mining/src/random_forest) · [Mã Feature Selection](../data_mining/src/feature_selection/rank_features.py) · [Ranking đã bàn giao](../data_mining/results/feature_selection/20261212T042826_151225Z/ranking.csv) · [Kết quả RF đã lưu](../data_mining/results/random_forest/20261212T061312_795217Z) · [Hợp đồng chung](../config/experiment.json)

## Dữ liệu và kiểm soát leakage

SHA-256 của dataset/raw/Superstore.csv là **58fb59c63089e564d835e4aabe19d371757de1137a5bf1888243ae386c4b7a97**. CSV có 9.994 dòng, 21 cột, 5.009 đơn, 793 khách, 1.871 dòng lỗ và không có ô thiếu. Các ID dòng được xác minh duy nhất và bao phủ toàn bộ CSV. Không có Row ID hoặc Order ID giao giữa các tập.

| Tập | Order Date đầu–cuối | Dòng | Dòng lỗ | Đơn |
| --- | --- | ---: | ---: | ---: |
| Train 2014–2015 | 2014-01-03 – 2015-12-31 | 4.095 | 774 | 2.007 |
| Validation 2016 | 2016-01-02 – 2016-12-31 | 2.587 | 477 | 1.315 |
| Test 2017 | 2017-01-01 – 2017-12-30 | 3.312 | 620 | 1.687 |

| Nguồn thông tin | Biến và giả định khả dụng | Quyết định |
| --- | --- | --- |
| Dòng hàng, giá, khuyến mãi | Sales, Quantity, Discount có tại lúc xác nhận giá. Sales là giá trị sau chiết khấu theo giả định chung. | Dùng cho cả hai bộ. Cần xác nhận giả định này nếu triển khai trên giao dịch trực tiếp. |
| Danh mục sản phẩm | Category, Sub-Category, Product Name lấy từ danh mục tại lúc đặt hàng. | Dùng cho cả hai bộ. |
| Khách, địa chỉ và vận chuyển | Segment, City, State, Postal Code, Region và Ship Mode là thuộc tính được giả định đã biết khi đặt hàng. | Dùng cho cả hai bộ. Ship Date là ngày giao quan sát sau đặt hàng nên bị loại. |
| Lịch đặt hàng | Year, Quarter, Month, Weekday suy từ Order Date, Monday = 0. | Bộ 16 dùng cả bốn. Bộ 15 bỏ Weekday theo cấu hình chung. |
| Kết quả kinh doanh | Profit chỉ dùng tạo y. IsLoss, Profit Margin, mọi tổng hợp nhãn theo đơn, khách hoặc sản phẩm và thông tin tương lai nằm ngoài allowlist. | Loại khỏi X. |
| Định danh và cột ngoài hợp đồng | Row ID, Order ID, Customer ID, Customer Name, Product ID, Country, Order Date thô. | Row ID, Order ID và Order Date chỉ truy vết/xuất. Country, mã và tên định danh không nằm trong hợp đồng đầu vào. |

Bộ 16 gồm 7 biến số và 9 biến phân loại, có 2.546 cột sau mã hóa trên Train, 2.910 khi refit. Bộ 15 có 6 biến số và 9 biến phân loại, tương ứng 2.545 và 2.909 cột. Pipeline impute số bằng median rồi chuẩn hóa với StandardScaler để giảm ảnh hưởng đơn vị đo. Biến phân loại impute theo mode rồi one-hot dạng sparse. Danh mục chưa gặp có khối chỉ báo toàn 0. Phần impute dùng cùng quy tắc RF và phục vụ tính ổn định khi có giá trị thiếu. CSV hiện tại không phát sinh giá trị cần điền. [Kiểm toán nguồn](../data_mining/results/knn/20261213T193142_065850Z/dataset_audit.json) · [Danh sách biến](../data_mining/results/knn/20261213T193142_065850Z/feature_sets.json)

## Chọn bằng validation và đánh giá cuối

KNN brute-force thử K ∈ {1, 3, 5, 7, 9, 11, 15, 21, 31, 51}, phiếu đều hoặc nghịch đảo khoảng cách, khoảng cách Manhattan (p=1) hoặc Euclidean (p=2). Có 40 cấu hình mỗi bộ, tổng 80. Mỗi bộ dùng lại preprocessing fit riêng trên Train 2014–2015 trong toàn bộ grid. N8 giữ phân bố lớp gốc. Quy tắc xếp hạng đã cố định là F1 lớp lỗ giảm dần, rồi Recall và Precision giảm dần, rồi K tăng dần và tên metric, weights, feature set theo thứ tự từ điển. Ngưỡng cố định nghiêm ngặt > 0,50, hòa xếp lớp 0. Pipeline lưu lựa chọn xong trước khi refit cả hai cấu hình trên 6.682 dòng 2014–2016 và chấm test. KNN không dùng RNG. Seed chung 42 được lưu để truy vết hợp đồng và RF.

| Validation 2016 | K | Khoảng cách và phiếu | Accuracy | Precision | Recall | F1 | ROC-AUC | AP |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 15 biến, được chọn | 7 | Manhattan, distance | 0.9393 | 0.9372 | 0.7191 | **0.8138** | 0.9538 | 0.8927 |
| 16 biến | 5 | Manhattan, distance | 0.9362 | 0.9021 | 0.7338 | 0.8092 | 0.9441 | 0.8740 |

| Test 2017 | Accuracy | Precision | Recall | F1 | ROC-AUC | AP | Specificity |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| KNN 15 biến | 0.9408 | 0.9344 | 0.7355 | **0.8231** | 0.9619 | 0.9022 | 0.9881 |
| KNN 16 biến | 0.9381 | 0.9209 | 0.7323 | 0.8158 | 0.9436 | 0.8778 | 0.9855 |
| Baseline lớp phổ biến (0) | 0.8128 | 0 | 0 | 0 | 0.5000 | 0.1872 | 1.0000 |

| Test 2017 | TN | FP | FN | TP | Fit (s) | Dự đoán (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| KNN 15 biến | 2.660 | 32 | 164 | 456 | 0.038 | 0.198 |
| KNN 16 biến | 2.653 | 39 | 166 | 454 | 0.047 | 0.185 |
| Baseline | 2.692 | 0 | 620 | 0 | — | — |

Ma trận theo lớp [0, 1], hàng là thực tế, cột là dự đoán. Mỗi ma trận có 3.312 dòng và FN + TP = 620. Precision, Recall và F1 dùng lớp 1 với zero_division=0. ROC-AUC và Average Precision (AP) dùng điểm bỏ phiếu cho lớp 1 lấy theo classes_. Specificity = TN / (TN + FP). Một FN là dòng lỗ bị bỏ qua. Một FP là dòng không lỗ bị gắn cờ, tạo thêm công việc kiểm tra.

Hai cấu hình đã khóa cùng dùng Manhattan và trọng số khoảng cách. Bộ 15 có Precision validation cao hơn với Recall thấp hơn, cho F1 cao hơn 0,0045 điểm tuyệt đối. Trên test, bộ 15 phát hiện thêm 2 dòng lỗ và gắn cờ nhầm ít hơn 7 dòng. Mức chênh lệch mô tả riêng thí nghiệm này vì K cũng thay đổi giữa hai bộ. Lần chạy được lưu mất 21.446 giây. Bảng thời gian gồm xử lý đầu vào trong fit và predict. Các lượt chạy lặp có thời lượng khác nhau theo tải máy và số luồng thư viện.

Test 2017 được giữ ngoài mọi lựa chọn và bước fit của N8, nhưng hợp đồng ghi nhận 2017 đã được xem trong thử sơ bộ của dự án. Điểm bỏ phiếu của KNN chưa được hiệu chuẩn thành xác suất nghiệp vụ. Hiệu năng đánh giá trên một năm và một dataset. Biến thời gian, địa lý, sản phẩm có thể thay đổi ở kỳ sau. KNN lưu dữ liệu đã biến đổi và chi phí dự đoán tăng theo quy mô tập fit.

[Grid và thời gian](../data_mining/results/knn/20261213T193142_065850Z/validation_grid.csv) · [Lựa chọn đã khóa](../data_mining/results/knn/20261213T193142_065850Z/selection.json) · [Metrics test](../data_mining/results/knn/20261213T193142_065850Z/test_metrics.csv) · [Classification report](../data_mining/results/knn/20261213T193142_065850Z/classification_reports.json)

## Bàn giao và tái lập

Run cục bộ chính nằm tại **E:/project/BI-Superstore-Deliverables/knn/20261213T193142_065850Z**. Hai CSV test_predictions_features_15.csv và test_predictions_features_16.csv có 3.312 dòng mỗi file. Khóa logic sau khi gộp là (Model, FeatureSet, RowID). RowID giữ đúng khóa nguồn. OrderID là chuỗi và OrderDate dùng yyyy-mm-dd. Split=test, Model=knn. ActualIsLoss và PredictedIsLoss là 0/1. LossProbability là tỷ trọng phiếu lớp 1, Threshold=0.50 và IsCorrect là Boolean. N9 có thể join về FactSales theo RowID và lọc hoặc giữ grain theo model và feature set để tránh nhân đôi dòng khi gộp hai thí nghiệm.

Hai pipeline knn_features_15.joblib và knn_features_16.joblib chứa preprocessing và các quan sát fit đã biến đổi. Các file này và CSV từng dòng chỉ ở thư mục bàn giao cục bộ. Git chứa số liệu tổng hợp, metadata, code và biểu đồ. [Metadata, phiên bản và checksum](../data_mining/results/knn/20261213T193142_065850Z/run.json)

Chạy từ repo bằng Python 3.11.9 và requirements đã pin. Dùng .venv hiện có nếu đã cài đủ.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$python = '.\.venv\Scripts\python.exe'
$artifacts = 'E:/project/BI-Superstore-Deliverables/knn'
& $python -m data_mining.src.knn.experiment --output-dir $artifacts
$run = (Get-ChildItem $artifacts -Directory | Sort-Object Name | Select-Object -Last 1).FullName
& $python -m data_mining.src.knn.verify_run $run
& $python -m pip check
& $python -m compileall -q data_mining scripts tests
& $python -m unittest discover -s tests -v
```

Lệnh experiment thực hiện tuning, khóa tham số, refit, đánh giá và xuất file trong một thư mục run mới. Để đối chiếu hai lần chạy, truyền thêm --compare-to với thư mục run trước vào verify_run. Để vẽ lại biểu đồ, cài matplotlib riêng ở thư mục công cụ, ngoài môi trường requirements chung.

```powershell
$plotTools = 'E:/project/BI-Superstore-Deliverables/knn-tools'
& $python -m pip install --target $plotTools -c requirements.txt matplotlib==3.10.8
$env:PYTHONPATH = $plotTools
& $python -m data_mining.src.knn.plot_results $run "$run/figures"
Remove-Item Env:PYTHONPATH
```

[Phân bố lớp](../evidence/knn/N8_01_Class_Distribution.png) · [Tuning và F1 theo K](../evidence/knn/N8_02_Validation_Tuning.png) · [Confusion matrices](../evidence/knn/N8_03_Confusion_Matrices.png) · [ROC và Precision–Recall](../evidence/knn/N8_04_ROC_and_Precision_Recall.png) · [Tổng hợp hai bộ biến](../evidence/knn/N8_05_Feature_Set_Comparison.png)

## Nghiệm thu N8

| Giai đoạn | Trạng thái | Kiểm tra đã thực hiện |
| --- | --- | --- |
| N8.1 Audit | PASS | Đọc hợp đồng, RF, ranking, tài liệu và quy trình PR. Validation RF chạy lại đủ 8 cấu hình với tham số đứng đầu khớp script test. |
| N8.2 Dữ liệu và split | PASS | SHA-256 đúng, đủ quần thể, không giao Row ID, Order ID và khớp nhãn nguồn. |
| N8.3 Preprocessing và leakage | PASS | Assert tập theo thời gian, kiểm tra allowlist, kiểm thử median, mode, scaling fit train, unseen category và binary class mapping. |
| N8.4 Feature sets | PASS | Hai tập biến đúng config và ghi kích thước sparse trước/sau refit. |
| N8.5 Tuning và validation | PASS | Tính metrics đủ 80 cấu hình, so lại thứ tự chọn từ grid. |
| N8.6 Refit và test | PASS | Fit 6.682 dòng, chấm 3.312 dòng mỗi cấu hình. Đối soát tất cả dự đoán và tính lại metric từ CSV. |
| N8.7 Evidence | PASS | Tạo 5 biểu đồ trực tiếp từ kết quả và kiểm tra hiển thị. CSV/JSON và log thực lưu kèm lần chạy. |
| N8.8 Export và tái lập | PASS | Hai file CSV đủ và duy nhất RowID từng bộ, reload hai pipeline lặp lại đúng điểm và lớp. Hai lần chạy khớp cả grid nếu loại thời lượng, lựa chọn, metric và CSV dự đoán. |
| Regression | PASS | 27/27 unit tests, gồm 21 test cũ và 6 test N8. pip check và compileall thành công. |
| Tài liệu | PASS | Báo cáo, lệnh tái lập, hướng dẫn bảo vệ và hợp đồng bàn giao trong Git. |
| N8.9 Git | PENDING tại thời điểm ghi báo cáo | Kết quả CI và merge được ghi trên PR vào dev. |

Codex hỗ trợ đọc repository, viết pipeline và kiểm thử, thực thi thí nghiệm, tạo biểu đồ từ output và soạn tài liệu. Log regression, xác minh export và validation RF nằm cùng thư mục bàn giao. N9 sẽ đọc CSV dự đoán để đối chiếu RF và tích hợp Power BI.
