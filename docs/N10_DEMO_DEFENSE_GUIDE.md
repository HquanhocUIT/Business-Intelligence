# Hướng dẫn demo và bảo vệ N10

| Bước | Mở màn hình nào và làm gì | Kết quả cần chỉ ra | Câu hỏi có thể gặp |
| --- | --- | --- | --- |
| 1. Mục tiêu | Mở bìa và Abstract. Nêu hai mục tiêu là phân tích giao dịch và rà rủi ro lỗ. | Một dòng bán là đơn vị phân tích. | Vì sao đặt song song bài toán BI và phân loại? |
| 2. Profiling | Mở CSV hoặc N1. Chỉ các nhóm cột và kiểm tra ID. | 9.994 dòng, 21 cột, 5.009 đơn, 1.871 dòng lỗ. | 32 ProductID có nhiều ánh xạ khác dòng giao dịch trùng thế nào? |
| 3. Star Schema | Mở sơ đồ model hoặc Section 1. Trỏ FactSales và sáu chiều. | RowID duy nhất, OrderID có thể lặp, ProductKey dùng ánh xạ tổ hợp. | Tại sao đếm đơn phải distinct? |
| 4. SSIS | Mở Control Flow và Data Flow từ ảnh N4 hoặc SSDT. Đi từ 00 đến 06. | CSV → chuyển Unicode → SQL staging → tra khóa bằng JOIN → thay fact trong giao dịch. | Validation và rollback nằm ở đâu? |
| 5. Nghiệm thu kho | Mở log SSIS và bảng kiểm thử. Nêu Run 4 lỗi có chủ đích, Run 8 thành công. | 9.994/9.994 dòng nạp, 0 từ chối ở Run 8, 6 FK hợp lệ. | Vì sao không chạy lại ETL trên kho bàn giao trong N10? |
| 6. Tổng quan Power BI | Mở Executive Overview. Xem số toàn kỳ rồi lọc 2017 và Furniture. | 5.009 đơn toàn kỳ. Sau lọc 564 đơn, 403 khách, 34,26% dòng bán lỗ. | Slicer truyền bộ lọc ra sao? |
| 7. BQ và drill | Mở Trends, Product và Discount. Mở rộng 2017 → Q4 → tháng 11 và Furniture → Tables. | Tháng 11/2017 có Sales 118.447,8250. Tables có 203/319 dòng lỗ; Furniture có hai nhóm chiết khấu tổng Profit âm. | Vì sao Profit âm trong BQ08 được xét sau tổng hợp? |
| 8. Excel | Mở ảnh gốc trong Section 2.4 cạnh Power BI Time, Category × Region và Ship Mode. | Standard Class 2.994, tổng 5.009. Category × Region khóa 2017. | Ảnh lịch sử khác với refresh Excel/Cube trực tiếp thế nào? |
| 9. KNN | Mở biểu đồ tuning và confusion matrix ở Section 3.1. | Fit 2014–2015, chọn năm 2016, refit 6.682 dòng và đánh giá năm 2017. KNN 15 dùng K=7, Manhattan, distance weights. | Vì sao chuẩn hóa và chỉ fit preprocessing trên train? |
| 10. So sánh | Mở trang Machine Learning Comparison. | F1 test KNN 15 = 82,31%, RF 16 = 83,50%. RF 16 có 12 báo nhầm, KNN 15 có 32. | Vì sao chọn RF 16 trên validation, và chi phí bỏ sót ảnh hưởng quyết định thế nào? |
| 11. Lọc rủi ro | Mở Risk Analysis, chuyển RF 16 sang KNN 15 rồi thử Furniture, West, 0%. | KNN 15 toàn test phát hiện 456/620. Tổ hợp lọc có 107 dòng và F1 trống do mẫu số thiếu. | Tại sao bảng dự đoán có bốn dòng cho mỗi RowID và doanh thu vẫn đúng? |
| 12. Kết luận | Nêu đề xuất rà giảm giá, lên kế hoạch theo thời gian và phân tích sai số. | Kết quả là đánh giá lịch sử. Cần kiểm tra kỳ mới và chi phí can thiệp trước khi triển khai. | Tỷ lệ lỗ quan sát có chứng minh giảm giá gây lỗ không? |

Chi tiết khái niệm, DAX, validation và giải thích theo màn hình có trong [N7](N7_POWER_BI_DEFENSE_GUIDE.md), [N8](N8_KNN_DEFENSE_GUIDE.md) và [N9](N9_ML_INTEGRATION_DEFENSE_GUIDE.md). [Danh mục bàn giao](N10_SUBMISSION_MANIFEST.md).
