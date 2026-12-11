# Bàn giao giữa Nguyên và Quân

Mỗi lần bàn giao ghi: ngày, người giao/nhận, commit hoặc link file, phiên bản
công cụ, cách chạy, kết quả kiểm tra, vấn đề còn mở. Người nhận xác nhận sau
khi chạy trên máy mình; không chỉ dựa vào ảnh của người giao.

| Mốc | Người giao → nhận | Đầu ra | Điều kiện nhận |
| --- | --- | --- | --- |
| Ngày 1 | Nguyên → Quân | Star schema, Data Dictionary, kiểu dữ liệu, khóa tra cứu | Rà đủ 6 chiều; chốt tên bảng/cột trước khi dựng cube |
| Ngày 1 | Quân → Nguyên | Measures, cách chia tập, danh sách biến | Cùng định nghĩa chỉ số và `config/experiment.json` |
| Ngày 2–3 | Nguyên → Quân | SQL, SSIS, kho nạp xong, `.bak`, log DQ | Restore được; đối chiếu số dòng/tổng tiền và Full Refresh hai lần |
| Ngày 2–3 | Quân → Nguyên | Row ID train/validation/test, ranking, bộ 16/15 biến | Hai mô hình dùng đúng cùng dòng; có bằng chứng chọn biến |
| Ngày 4–5 | Quân → Nguyên | SSAS project, `.abf`, MDX 01–10, Excel | Deploy/process hoặc restore được; đủ kết quả và bộ lọc |
| Ngày 4–5 | Nguyên → Quân | Power BI, KNN 16/15 | Mở được, đúng nguồn dữ liệu, có tham số và metrics |
| Ngày 4–5 | Quân → Nguyên | RF 16/15, baseline, kết quả | Có seed, tham số, phiên bản và Confusion Matrix |
| Ngày 6–7 | Hai chiều | Bảng đối chiếu, báo cáo, minh chứng | Chạy chéo máy và kiểm tra bộ nộp |

Các mốc tính từ ngày nhóm bắt đầu; chưa gán ngày lịch hay hạn nộp thực tế.

## Nơi lưu đầu ra

- Dữ liệu tại `dataset/`; code/kết quả Python tại `data_mining/`.
- Ảnh từ công cụ ngoài lưu theo nhóm trong `evidence/`: `ssis`, `ssas`,
  `mdx`, `power_bi`, `excel_pivot`, `report`.
- SQL scripts, project BI, backup và báo cáo gốc làm/lưu bên ngoài VS Code;
  ghi link và phiên bản trong nhật ký để người còn lại lấy được.
- Khi nộp bài mới gom file theo yêu cầu; ảnh không thay thế file gốc.

## Nhật ký

| Ngày | Người giao | Người nhận | Đầu ra / commit / link | Kiểm tra trên máy nhận | Vấn đề còn mở |
| --- | --- | --- | --- | --- | --- |
| Chưa bàn giao | | | | | |
