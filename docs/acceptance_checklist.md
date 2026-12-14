# Checklist nghiệm thu

Acceptance values below were reproduced by N1 profiling and live SQL read-only checks on 2026-12-12.
Nếu CSV thực tế khác, ghi checksum và nguyên nhân; không sửa dữ liệu để ép khớp.

| Chỉ số | Theo kế hoạch |
| --- | ---: |
| Sales lines | 9994 |
| Distinct OrderID | 5009 |
| Distinct CustomerID | 793 |
| Total Sales | 2297200.8603 |
| Total Profit | 286397.0217 |
| Total Quantity | 37873 |
| Loss Lines | 1871 |
| Loss Rate (hiển thị) | 18.72% |
| Profit Margin (hiển thị) | 12.47% |
| Average Order Value | 458.6147 |
| Average Discount (hiển thị) | 15.62% |

- [ ] Ghi nguồn tải CSV, SHA-256, encoding, số dòng/cột và khoảng năm.
- [ ] Chốt phiên bản công cụ, schema và nguồn kết nối Power BI.
- [ ] Full Refresh hai lượt: RowID duy nhất, số đọc = số nạp + số loại.
- [ ] Hai lượt có cùng số dòng, tổng Sales, Profit, Quantity.
- [ ] Restore `.bak`; deploy/process hoặc restore `.abf` trên máy người còn lại.
- [ ] Đủ câu 01–10 trên Cube Browser, MDX, Power BI; lưu phạm vi lọc.
- [ ] Đối chiếu SQL, SSAS, MDX, Power BI, Excel trên toàn bộ dữ liệu và Furniture năm 2017.
- [ ] Lưu Row ID chia tập; kiểm tra không giao nhau và đúng năm.
- [ ] Baseline + KNN 16/15 + RF 16/15 có seed, tham số, phiên bản, confusion matrix, Accuracy, Precision, Recall, F1 lớp 1.
- [ ] Có ranking từ Validation; không chọn tham số bằng Test.
- [ ] Nêu rõ Test 2017 từng được quan sát trong lần thử sơ bộ.
- [ ] Hai người dùng Python 3.11 cùng bản vá, cài requirements trong venv và chạy chéo phần của nhau.
- [ ] PR có title đúng mẫu, ba mục Vấn đề/Sửa/Minh chứng có nội dung.
- [ ] PR tính năng vào dev có `CI`, `PR policy`, `PR format` xanh; không yêu cầu approval.
- [ ] Chỉ HquanhocUIT tạo/merge PR dev vào main; GitHub protection/ruleset đang bật.
- [ ] README có lệnh Python thực tế; nhật ký có link file ngoài và cách ETL/restore/deploy/kết nối.
- [ ] Ảnh từ công cụ ngoài được lưu đúng nhóm trong `evidence/`.
- [ ] Báo cáo DOCX/PDF tối đa 100 trang, đủ ảnh minh chứng và backup.
- [ ] Người nộp tự kiểm tra quyền thư mục chia sẻ theo yêu cầu môn học.

Ghi số đo thực tế vào `docs/reconciliation.csv`; ô trống là chưa đo, không phải 0.

N0?N4 manual acceptance: 15/15 PASS (N4_20); build 0 errors/warnings (N4_22). N5 backup + VERIFYONLY WITH CHECKSUM PASS; teammate restore/cube processing pending. See docs/handover.md for historical versus newly executed checks.

N6 đã mở và refresh trong Power BI Desktop. [Hướng dẫn và kết quả N6](N6_POWER_BI.md) ghi 189/189 kiểm tra đạt, gồm đối chiếu SQL–DAX, ảnh model và trang kiểm tra có dữ liệu thực. Các mục đối chiếu liên công cụ vẫn theo trạng thái trong bảng checklist.


N8 đã xác minh CSV và các tập theo thời gian, chạy 80 cấu hình, khóa kết quả theo validation trước khi chấm 2017 và đối soát 3.312 dự đoán trên mỗi bộ 15/16 biến. Các kiểm tra Python đạt 27/27. [Nghiệm thu N8 và phạm vi kiểm tra](N8_KNN.md#nghiệm-thu-n8)
