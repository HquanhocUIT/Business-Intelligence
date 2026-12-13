# Quy tắc làm việc chung — BI Superstore

## 1. Phạm vi và phân công

VS Code tập trung vào `dataset/` và `data_mining/`. SSIS, SSAS, MDX,
Power BI, Excel và báo cáo làm bằng công cụ bên ngoài; ảnh minh chứng
lưu trong `evidence/` theo từng phần.

| Người | Công việc trong VS Code | Phần bên ngoài / thư mục minh chứng |
| --- | --- | --- |
| Nguyên | Profiling, chuẩn bị dữ liệu, `data_mining/src/knn` | SQL DW, SSIS → `evidence/ssis`; Power BI → `evidence/power_bi` |
| Quân | Chia tập, `data_mining/src/feature_selection`, `data_mining/src/random_forest` | SSAS → `evidence/ssas`; MDX → `evidence/mdx`; Excel → `evidence/excel_pivot` |
| Cả hai | `dataset`, `data_mining/src/common`, baseline, cấu hình, requirements | Báo cáo, đối chiếu và kiểm thử chéo |

Dùng một bộ dữ liệu và code chung. Kế hoạch DOCX trong `docs/` là tài liệu
tham khảo; số liệu và kết quả sơ bộ phải được kiểm chứng bằng lần chạy thực tế.
Project BI, backup và báo cáo ngoài workspace ghi link tại `docs/handover.md`.

- Trên máy Nguyên, toàn bộ công việc thực hiện trong duy nhất `E:\project\Business-Intelligence`. Chuyển nhánh ngay trong workspace này. Chỉ tạo clone, worktree hoặc thư mục dự án bên ngoài khi người dùng cấp phép rõ ràng.
- Lưu bản bàn giao, công cụ cài riêng và tệp tạm của máy vào `deliverables/`, `.tools/` và `.tmp/` trong repo. Các thư mục này được Git bỏ qua. Đường dẫn tương đối tính từ checkout hiện tại để giữ nguyên cách thiết lập của Quân.

## 2. Git và bàn giao

- Dùng repo `HquanhocUIT/Business-Intelligence` theo luồng **feature → dev → main**.
- `dev` là nhánh tích hợp. Nguyên tạo PR từ nhánh riêng vào `dev`, không tạo PR
  tính năng trực tiếp vào `main`. Quân cũng dùng PR vào `dev` cho phần mình làm.
- PR vào `dev` cần `CI`, `PR policy`, `PR format` thành công, nhánh cập nhật và
  giải quyết các thảo luận. Không yêu cầu người khác review hoặc approve.
- Chỉ **Quân — tài khoản `HquanhocUIT`** tạo PR `dev → main` và merge vào `main`.
  PR vào `main` chỉ nhận head `dev` từ chính repo này và tác giả `HquanhocUIT`.
- `main` yêu cầu PR và ba check thành công kể cả với admin; không yêu cầu approval.
- GitHub giới hạn cập nhật `main` cho tài khoản `HquanhocUIT` (User ID 205644525).
  Tài khoản này được miễn riêng quy tắc chặn cập nhật; vẫn phải qua PR và đủ ba check.
  Giữ Nguyên ở quyền collaborator Write, không cấp Admin hoặc quyền bypass.
- Cả `dev` và `main` cấm push trực tiếp, force-push và xóa nhánh. Quyền merge
  được thực thi bằng protection/ruleset trên GitHub; chi tiết ở `docs/git_workflow.md`.
- Nhánh ví dụ: `nguyen/knn`, `quan/random-forest`, `quan/feature-selection`.
- Pull trước khi làm, commit theo thay đổi nhỏ; xem `git diff` trước khi push.
- Tạo nhánh tính năng từ `dev`; chọn base `dev` khi mở PR và kiểm tra kết quả CI.
- Title PR: `type(scope): mô tả ngắn` hoặc `type: mô tả ngắn`, tối đa 100 ký tự.
  Type: `feat`, `fix`, `docs`, `test`, `ci`, `refactor`, `perf`, `build`, `chore`, `revert`.
- Description bắt buộc có đúng ba mục theo thứ tự: `## 1. Vấn đề`,
  `## 2. Sửa`, `## 3. Minh chứng`, mỗi mục có nội dung thật.
  Minh chứng có thể là lệnh test và kết quả, ảnh/log, link CI hoặc kiểm tra thủ công.
  Không để trống, chỉ ghi TODO hay giữ comment mẫu. Xem ví dụ tại `docs/git_workflow.md`.
- Không force-push vào `main` hoặc ghi đè thay đổi người khác khi xử lý conflict.
- Đổi dữ liệu, danh sách biến, cách chia tập hoặc requirements phải báo người còn lại.
- Project BI/báo cáo ngoài workspace thống nhất một người sửa mỗi lần; ghi link,
  phiên bản và cách mở trong `docs/handover.md`.
- Ảnh đặt đúng thư mục, tên rõ bước hoặc mã câu, ví dụ
  `evidence/mdx/01_sales_by_month.png`. Ghi bộ lọc và nhận xét vào nhật ký
  hoặc bảng đối chiếu để người còn lại hiểu được kết quả.

## 3. Python và phiên bản thư viện

- Cả hai dùng **Python 3.11 x64**, cùng bản vá 3.11.x; ghi bản cụ thể vào
  `docs/tool_versions.md`. Tạo `.venv` bằng `py -3.11 -m venv .venv`.
- Chỉ sửa phiên bản ở `requirements.txt` gốc; `data_mining/requirements.txt`
  dẫn về file này. Không nâng thư viện riêng trên một máy.
- Muốn thêm thư viện: chốt phiên bản cụ thể, cập nhật requirements và cài thử
  trên cả hai máy. Không ghi đè bằng freeze từ môi trường Python toàn máy.
- Chạy lệnh từ gốc repository. Dùng `pathlib` và đường dẫn tương đối;
  không hardcode ổ đĩa, tên user hoặc instance cá nhân.
- Mọi dữ liệu chung nằm trong `dataset/`; code/kết quả ML trong `data_mining/`.
  Cấu hình thực nghiệm chuẩn ở `config/experiment.json`.
- Không commit `.venv`, mật khẩu/token hoặc cấu hình cá nhân.
- Công cụ BI cài và chạy riêng; requirements chỉ quản lý Python.
- Code/tài liệu dùng UTF-8; CSV gốc giữ nguyên byte, đọc bằng `cp1252`.

## 4. Quy tắc dữ liệu chung

- Grain là một dòng chi tiết đơn hàng. `Row ID` duy nhất, `Order ID` có thể
  lặp; đếm đơn phải đếm Order ID khác nhau.
- Giữ CSV gốc bất biến trong `dataset/raw`; lưu nguồn tải và SHA-256.
  Theo kế hoạch có 9994 dòng, 21 cột, năm 2014–2017; phải kiểm lại từ CSV.
- Dữ liệu làm sạch ở `dataset/processed`, biến ở `dataset/features`, Row ID
  chia tập ở `dataset/splits`; không tạo hai bản riêng theo tên người.
- Giữ tên cột nguồn; ghi kiểu dữ liệu và cách xử lý thiếu trong
  `dataset/dictionary`. Log dòng lỗi kèm Row ID và lý do trong `dataset/quality_logs`.
- Parse ngày theo `%m/%d/%Y`; mã nghiệp vụ và Postal Code đọc dạng chuỗi.
  Giá trị Discount 0.20 biểu diễn 20%.
- `IsLoss = 1` khi `Profit < 0`, bằng 0 khi Profit hợp lệ và không âm.
  Profit âm hợp lệ; Profit thiếu/sai kiểu phải ghi lỗi, không gán thành không lỗ.
- Kho bên ngoài dùng FactSales và sáu chiều Date, Product, Customer,
  Geography, ShipMode, Discount. Tra sản phẩm theo tổ hợp Product ID,
  Product Name, Category, Sub-Category; địa lý phân biệt City cùng State/Region.
- Sales/Profit dùng DECIMAL(19,4), Discount DECIMAL(5,2), Quantity/khóa INT,
  IsLoss TINYINT. Full Refresh phải đối chiếu số đọc = số nạp + số loại;
  hai lượt cùng nguồn có cùng số dòng, Row ID và tổng measures.

## 5. Quy tắc ML cho cả hai mô hình

- Seed 42, 16 biến và bộ 15 bỏ Weekday theo `config/experiment.json`.
  Year/Quarter/Month/Weekday suy ra từ Order Date; Monday=0, Sunday=6.
- Không đưa Profit, IsLoss, Row ID, Order ID, mã định danh, tên khách
  hoặc ngày giao thực tế vào X. Chỉ dùng Profit tạo y, Row ID truy vết.
- Sales dùng theo giả định giá trị sau giảm giá đã có lúc đặt hàng;
  ghi giả định và rà thời điểm có sẵn của từng biến trong báo cáo.
- Chia theo thời gian: Train 2014–2015, Validation 2016, Test 2017.
  Không random split. Quân bàn giao `train_row_ids.csv`,
  `validation_row_ids.csv`, `test_row_ids.csv` trong `dataset/splits`,
  mỗi file một cột `Row ID`. Hai mô hình dùng đúng cùng các dòng.
- Theo kế hoạch: Train 4095/774 dòng lỗ, Validation 2587/477, Test 3312/620.
  Kiểm lại dữ liệu, bảo đảm tập không giao nhau và bao phủ dòng hợp lệ.
- Đọc dữ liệu, preprocessing và metrics dùng code `data_mining/src/common`.
  Thống nhất thứ tự biến và quy tắc thiếu/unseen category.
- Dùng Pipeline/ColumnTransformer. Fit imputer/encoder/scaler chỉ trên Train
  khi tuning. KNN chuẩn hóa số và encode phân loại; RF encode phân loại.
- Quân chọn biến bằng permutation importance trên Validation, chấm F1 lớp 1.
  Lưu ranking và tham số. Bỏ Weekday xuất phát từ thử sơ bộ, cần minh chứng chạy lại.
- Chọn tham số bằng Validation; khóa cấu hình rồi fit lại Train + Validation
  và chấm Test. Không chọn biến, ngưỡng hoặc tham số bằng Test.
- Ghi rõ Test 2017 đã được quan sát trong thử sơ bộ; các F1 trong kế hoạch
  là số tham khảo, không điền vào kết quả chạy mới.
- So sánh baseline lớp phổ biến, KNN 16/15, RF 16/15. Lưu confusion matrix
  với thứ tự lớp `[0, 1]`, Accuracy, Precision, Recall, F1 lớp 1;
  metric không xác định dùng `zero_division=0`.
- Lưu seed, tham số, phiên bản thư viện, checksum dữ liệu và commit theo run
  tại `data_mining/results/<model>/<run_id>/`; không ghi đè run cũ.

## 6. Chỉ số và minh chứng BI

| Chỉ số | Công thức chung |
| --- | --- |
| Total Sales / Profit / Quantity | SUM cột tương ứng |
| Total Orders / Unique Customers | DISTINCTCOUNT OrderID / CustomerID nghiệp vụ |
| Total Sales Lines / Loss Lines | COUNT dòng fact / SUM(IsLoss) |
| Loss Rate | Loss Lines / Total Sales Lines |
| Profit Margin | Total Profit / Total Sales |
| Average Order Value | Total Sales / Total Orders |
| Average Discount | AVG Discount theo dòng |

Tỷ lệ tính từ tổng trong ngữ cảnh lọc, mẫu số 0 trả về trống. Làm tròn sau
khi tính: tiền 4 chữ số thập phân, tỷ lệ hiển thị 2 chữ số phần trăm.
Không cộng distinct count của các nhóm con. Dùng YearMonth/YearQuarter
để không trộn tháng/quý giữa các năm.

Giữ mã 01–10 thống nhất trên SSAS Manual, MDX, Power BI:

1. Tháng có doanh thu cao nhất — YearMonth.
2. Quý có lợi nhuận cao nhất — YearQuarter.
3. Vùng có Profit Margin cao nhất.
4. Bang có nhiều Loss Lines nhất — State kèm Region.
5. Category có doanh thu cao nhất.
6. SubCategory có Loss Rate cao nhất — kèm Category và số dòng.
7. Loss Rate và số dòng theo nhóm Discount: 0%, (0%,20%], (20%,40%], >40%.
8. Nhóm Discount có tổng Profit âm trong Furniture.
9. Segment đóng góp Profit cao nhất.
10. Ship Mode có nhiều đơn nhất — distinct OrderID.

Chụp ảnh kết quả, ghi bộ lọc, nhận xét và đề xuất. Đối chiếu toàn dữ liệu và
Furniture năm 2017 trong `docs/reconciliation.csv`. Nguồn Power BI chờ xác
nhận của giảng viên; Excel kết nối cube theo kế hoạch.

## 7. Hoàn thành

Code Python phải có lệnh chạy và kết quả để người còn lại chạy được.
Phần làm ngoài VS Code phải có ảnh evidence, link file gốc và cách mở/bàn giao.
Dùng `docs/handover.md` và `docs/acceptance_checklist.md` để theo dõi.

Báo cáo DOCX/PDF tối đa 100 trang, làm bên ngoài; ảnh lưu `evidence/report`.
Khi nộp bài mới gom project, backup, báo cáo và code theo cấu trúc môn học.
Workspace hằng ngày giữ `dataset/`, `data_mining/` và `evidence/` như README.
Video và tích hợp dự đoán vào Power BI là tùy chọn sau phần bắt buộc.
