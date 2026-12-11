# BI Superstore — Nguyên & Quân

Workspace VS Code tập trung vào dữ liệu và Data Mining bằng Python 3.11.
SSIS, SSAS, MDX, Power BI, Excel và báo cáo làm bằng công cụ bên ngoài;
chụp minh chứng rồi lưu vào `evidence/` theo từng phần.

## Cây thư mục

```text
BI_Superstore/
├── dataset/                       # Dữ liệu chung của cả hai
│   ├── raw/                       # CSV gốc, giữ nguyên
│   ├── processed/                 # Dữ liệu đã làm sạch
│   ├── features/                  # Dữ liệu/danh sách biến 16 và 15 biến
│   ├── splits/                    # Row ID train/validation/test chung
│   ├── dictionary/                # Ý nghĩa cột, quy tắc xử lý
│   ├── profiling/                 # Kết quả kiểm tra dữ liệu
│   └── quality_logs/              # Dòng lỗi và lý do
├── data_mining/                    # Code Python trong VS Code
│   ├── src/
│   │   ├── common/                # Đọc dữ liệu, preprocess, metrics chung
│   │   ├── baseline/              # Dự đoán lớp phổ biến
│   │   ├── feature_selection/     # Quân: chọn biến
│   │   ├── knn/                   # Nguyên: KNN 16/15 biến
│   │   └── random_forest/         # Quân: RF 16/15 biến
│   ├── notebooks/                # Thăm dò nếu cần
│   ├── models/                   # Mô hình đã lưu
│   ├── results/
│   │   ├── baseline/
│   │   ├── feature_selection/
│   │   ├── knn/
│   │   └── random_forest/
│   └── requirements.txt          # Dẫn về requirements gốc
├── evidence/                      # Minh chứng từ công cụ bên ngoài
│   ├── ssis/
│   ├── ssas/
│   ├── mdx/
│   ├── power_bi/
│   ├── excel_pivot/
│   ├── report/
│   └── videos/                   # Tùy chọn
├── config/
│   └── experiment.json           # Seed, chia tập, bộ biến
├── docs/                         # Kế hoạch gốc, bàn giao, bảng đối chiếu
├── .github/                      # CI, PR template và cấu hình bảo vệ nhánh
├── scripts/                      # Kiểm tra hướng PR, công cụ quản trị GitHub
├── tests/                        # Kiểm thử cấu hình, môi trường ML, PR policy
├── requirements.txt              # Phiên bản thư viện chung
├── .python-version               # 3.11
├── project_rules.md
└── README.md
```

Thư mục trống có `.gitkeep` để giữ cấu trúc khi đưa lên Git.

## Thiết lập Python 3.11 (PowerShell)

Cài Python 3.11 x64, mở terminal ở gốc `BI_Superstore`:

```powershell
py -3.11 --version
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe --version
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
```

Nếu máy không có lệnh `py`, dùng đường dẫn tới `python.exe` của Python 3.11
để tạo venv. Nếu đã có `.venv` Python 3.10, đổi tên venv đó trước khi tạo mới.
Trong VS Code chọn interpreter `.venv\Scripts\python.exe`.
Hai người dùng cùng bản vá 3.11.x, ghi số cụ thể ở `docs/tool_versions.md`.

Requirements khóa phiên bản cho xử lý CSV và ML. Jupyter/thư viện biểu đồ
chưa được thêm; nếu cần, cả hai thống nhất phiên bản rồi cập nhật file gốc.
Hiện workspace mới có bộ khung, chưa có CSV hoặc script huấn luyện.

## Cách làm chung

1. Đặt CSV gốc ở `dataset/raw`, ghi nguồn và kết quả profiling.
2. Lưu dữ liệu xử lý, features và Row ID chia tập trong `dataset/` để cả hai dùng chung.
3. Nguyên làm KNN; Quân làm feature selection và Random Forest. Dùng chung
   `config/experiment.json`, code `data_mining/src/common` và baseline.
4. Lưu metrics/tham số theo run trong `data_mining/results/<model>/<run_id>/`.
5. Làm SSIS/SSAS/Power BI/Excel bằng công cụ tương ứng rồi chụp ảnh vào `evidence/`.
   Với câu nghiệp vụ, đặt tên ví dụ `01_sales_by_month.png` và ghi bộ lọc.
6. Điền bảng `docs/reconciliation.csv` và nhật ký `docs/handover.md`.

Project gốc bên ngoài (`.sln`, `.dtproj`, `.dwproj`, `.pbix`, `.xlsx`), backup
`.bak`/`.abf` và báo cáo cuối lưu tại nơi nhóm thống nhất; ghi link bàn giao
trong `docs/handover.md`. Khi nộp bài, gom các file đó theo yêu cầu môn học.
Ảnh evidence dùng để minh chứng, không thay thế các file phải nộp.

## Git và CI trước khi merge

Repo: [Business-Intelligence](https://github.com/HquanhocUIT/Business-Intelligence).
Luồng chung: **nhánh tính năng → dev → main**.
Nguyên mở PR vào `dev`, có CI xanh và một review trước khi merge.
Chỉ Quân (`HquanhocUIT`) tạo và merge PR `dev → main`.

```powershell
git switch dev
git pull --ff-only origin dev
git switch -c nguyen/knn
# Sửa code, chạy kiểm tra, commit rồi push nhánh này và mở PR base dev.
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

CI chạy khi push mọi nhánh (kể cả trước khi mở PR) và khi cập nhật PR.
CI dùng Python 3.11 trên Windows và Ubuntu: cài requirements, `pip check`,
biên dịch code, kiểm thử hợp đồng dữ liệu/cấu hình và smoke test môi trường ML.
Check riêng `PR policy` kiểm tra hướng PR và tác giả PR phát hành bằng code
ở nhánh đích. Check `PR format` kiểm tra title dạng `type(scope): mô tả`
hoặc `type: mô tả` (tối đa 100 ký tự) và description đủ ba mục có nội dung:

```markdown
## 1. Vấn đề
## 2. Sửa
## 3. Minh chứng
```

Ví dụ title: `ci(pr): kiểm tra title và description`. Template có hướng dẫn
điền từng mục; sửa title/description sẽ chạy lại check mà không cần commit mới.
Chưa có các file Row ID chia tập thì test tương ứng được skip rõ ràng;
chưa kiểm chứng chất lượng mô hình hoặc số liệu Superstore thực tế.
Chi tiết bảo vệ nhánh và cách đồng bộ sau phát hành ở `docs/git_workflow.md`.
