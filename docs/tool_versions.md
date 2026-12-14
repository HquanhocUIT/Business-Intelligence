# Phiên bản công cụ dùng chung

| Công cụ | Phiên bản / trạng thái |
| --- | --- |
| Python x64 | **3.11.x** — cả hai thống nhất cùng bản vá |
| Thư viện Python | Khóa `==` trong `requirements.txt` gốc |
| SQL Server / SSIS / SSAS | Ghi phiên bản thực tế khi làm ngoài workspace; SSAS dùng Multidimensional |
| Visual Studio / SSDT / SSMS | Ghi phiên bản thực tế của hai máy |
| Power BI Desktop (Nguyên) | 2.160.1233.0 |
| Excel | Hai máy ghi phiên bản khi đối chiếu |
| Nguồn Power BI N6 | SuperstoreDW Import qua Windows Authentication. Nguồn nộp cuối theo xác nhận giảng viên |
| Tự động hóa Power BI | Modeling MCP 1.0.1 chỉ đọc, Report Authoring CLI 0.5.0, Desktop Bridge CLI 1.1.0 |

| Máy | Python 3.11.x cụ thể | Cài requirements / pip check |
| --- | --- | --- |
| Nguyên | CHƯA GHI | CHƯA KIỂM TRA |
| Quân | CHƯA GHI | CHƯA KIỂM TRA |

Python yêu cầu hiện tại là 3.11. `.python-version` chọn nhánh 3.11;
hai người ghi bản vá cụ thể vào bảng sau khi cài.
Đã tìm thấy Python 3.11.9 x64 và tạo venv `.venv` của workspace bằng bản này.
Kết quả kiểm tra được thể hiện trong CI trên GitHub; hai người vẫn ghi bản
Python thực tế trên máy mình vào bảng và cài/kiểm tra theo README.

Project BI làm/lưu bên ngoài VS Code; ảnh minh chứng đặt trong `evidence/`.
Link file gốc và phiên bản công cụ ghi vào `docs/handover.md`.
