# N9 — Hướng dẫn bảo vệ tiếng Việt

1. **N9 làm gì?** So sánh bốn cấu hình dự đoán lỗ và đưa các dự đoán lịch sử đã kiểm chứng vào Power BI.
2. **Vì sao cần Power BI?** Quản lý có thể xem lỗi theo Category, Region và Discount, rồi rà xuống từng dòng.
3. **KNN khác RF thế nào?** KNN bỏ phiếu theo hàng xóm gần. RF tổng hợp dự đoán từ 100 cây.
4. **Vì sao cùng test?** Cùng RowID, nhãn và năm đối chiếu làm cho chênh lệch chỉ số có ý nghĩa.
5. **Bao nhiêu dòng?** Train 4.095, validation 2.587, test 3.312 gồm 620 dòng lỗ. Refit 6.682.
6. **Chọn biến để làm gì?** Giữ đầu vào gọn và kiểm tra cấu hình ổn định theo validation.
7. **Tại sao bỏ Weekday?** Đây là cấu hình 15 đã thống nhất. KNN đồng thời đổi K nên không quy toàn bộ chênh lệch cho Weekday.
8. **Tại sao loại Profit?** Profit trực tiếp quyết định nhãn lỗ và phát sinh ở kết quả giao dịch.
9. **Vì sao chia theo thời gian?** Để mô phỏng huấn luyện từ kỳ trước và đánh giá kỳ sau.
10. **F1 test thực tế?** KNN 15 đạt 82,31%, KNN 16 đạt 81,58%, RF 15 đạt 83,26%, RF 16 đạt 83,50%.
11. **Chọn mô hình nào?** RF 16 vì F1 validation 84,30%, cao nhất trong bốn cấu hình.
12. **Test ai cao nhất?** RF 16 cao nhất theo F1 quan sát, RF 15 cao nhất theo ROC-AUC và AP.
13. **Accuracy đủ chưa?** Baseline đoán mọi dòng không lỗ đạt 81,28% Accuracy nhưng bỏ sót cả 620 dòng lỗ.
14. **Precision và Recall?** Precision là tỷ lệ thật sự lỗ trong cảnh báo. Recall là tỷ lệ dòng lỗ được phát hiện.
15. **F1 là gì?** Trung bình điều hòa của Precision và Recall, ưu tiên cả hai cùng tốt.
16. **ROC-AUC và AP là gì?** ROC-AUC đo khả năng xếp điểm dòng lỗ cao hơn dòng không lỗ. AP tóm lược Precision–Recall.
17. **Đọc ma trận thế nào?** Hàng là thật, cột là dự đoán. RF 16 có TN 2.680, FP 12, FN 167 và TP 453.
18. **FN tác động gì?** Một dòng thực sự lỗ không vào danh sách rà soát.
19. **FP tác động gì?** Một dòng không lỗ bị đưa vào hàng đợi kiểm tra.
20. **Loss Score có hiệu chuẩn?** Chưa. Điểm dùng xếp hạng và gắn cờ theo ngưỡng, chưa diễn giải như xác suất nghiệp vụ.
21. **Nối FactSales thế nào?** Quan hệ một chiều từ FactSales RowID sang MLPredictions RowID.
22. **Vì sao RowID?** Đây là khóa duy nhất của dòng bán hàng. Một OrderID có thể chứa nhiều dòng.
23. **Vì sao RowID lặp?** Một dòng có một dự đoán cho mỗi trong bốn thí nghiệm.
24. **Tránh trùng đếm thế nào?** Đếm distinct RowID cho dòng bán, dùng ExperimentID khi tính metrics mô hình và giữ doanh thu trong FactSales.
25. **DAX hoạt động thế nào?** DAX cộng bốn cờ lỗi theo bộ lọc, tính tỷ lệ bằng DIVIDE và trả BLANK khi mẫu số bằng 0. Toàn model có 13.248 dự đoán nhưng chỉ 3.312 dòng bán distinct.
26. **Cách chọn model?** Slicer dùng DimMLExperiment và yêu cầu một cấu hình khi xem confusion matrix.
27. **Category, Region hoặc Discount thay đổi gì?** Các chiều lọc FactSales rồi truyền đến dòng dự đoán. Kiểm thử DAX đã so các giá trị này với Python.
28. **Vì sao AUC toàn tập cố định?** Đó là số được tính trước từ score của toàn bộ tập test hoặc validation. Nhãn phạm vi hiển thị trên trang so sánh.
29. **Trang rủi ro giúp gì?** Xem nhóm có nhiều cảnh báo hoặc bỏ sót, rồi rà từng dòng đã gắn cờ.
30. **Trang so sánh giúp gì?** Đặt F1, Precision, Recall, ROC-AUC, AP và số lỗi của cả bốn cấu hình cạnh nhau.
31. **Có dự đoán trực tiếp không?** Hai trang dùng đầu ra lịch sử đã import. Chưa triển khai suy luận cho giao dịch mới.
32. **Giới hạn thời gian?** Dữ liệu chỉ bao phủ 2014–2017, test 2017 từng được xem trong thử sơ bộ.
33. **Có bảo đảm tránh lỗ không?** Không có thí nghiệm can thiệp để quy số tiền tiết kiệm cho dự đoán.
34. **Triển khai thật cần gì?** Xác nhận trường đầu vào tại lúc đặt hàng, thử kỳ mới, hiệu chuẩn điểm và đo hiệu quả quy trình rà soát trước khi áp dụng.

[Xem số liệu và trạng thái nghiệm thu](N9_ML_INTEGRATION.md)
