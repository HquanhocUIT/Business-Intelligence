# Hướng dẫn bảo vệ N8 — KNN dự đoán dòng bán hàng lỗ

1. **KNN là gì?** K-Nearest Neighbors phân loại một dòng mới theo nhãn của K dòng đã biết có đặc trưng gần nó nhất.
2. **Vì sao dùng KNN?** KNN cho phép kiểm tra giả thuyết rằng các dòng bán hàng có thông tin đặt hàng tương tự thường có cùng rủi ro lỗ. Đây là một cách tiếp cận khác cây quyết định trên cùng dữ liệu Superstore.
3. **Dự đoán một dòng thế nào?** Pipeline điền thiếu nếu có, chuẩn hóa biến số và mã hóa biến phân loại. KNN tính khoảng cách, chọn K dòng gần nhất, rồi gắn cờ khi tỷ trọng phiếu lớp lỗ lớn hơn 0,5.
4. **K có ý nghĩa gì?** K là số hàng xóm được bỏ phiếu. K nhỏ phản ứng mạnh với từng hàng xóm. K lớn tổng hợp nhiều trường hợp hơn và có thể làm loãng tín hiệu lớp lỗ.
5. **Euclidean Distance là gì?** Căn bậc hai của tổng bình phương chênh lệch trên các tọa độ sau biến đổi. Chênh lệch lớn trên một tọa độ có ảnh hưởng mạnh.
6. **Manhattan Distance là gì?** Tổng trị tuyệt đối của các chênh lệch sau biến đổi. Đây là khoảng cách được chọn cho cả hai bộ biến.
7. **Vì sao cần scaling?** Sales, Discount và Quantity dùng các đơn vị và thang khác nhau. Chuẩn hóa giúp đơn vị gốc của Sales ít chi phối khoảng cách.
8. **StandardScaler hoạt động thế nào?** Trừ trung bình rồi chia độ lệch chuẩn học từ dữ liệu fit. Vòng tuning chỉ học từ 2014–2015. Lần fit cuối học lại trên 2014–2016.
9. **Vì sao One-Hot Encoding?** Mỗi giá trị danh mục có một cột chỉ báo. Cách này tránh gán khoảng cách theo thứ tự tùy ý cho City, Segment hoặc Product Name. Danh mục chưa gặp được biểu diễn bằng khối chỉ báo toàn 0.
10. **Vì sao loại Profit?** Điều kiện Profit < 0 trực tiếp tạo nhãn IsLoss = 1. Đưa Profit vào đầu vào sẽ cho mô hình biết câu trả lời.
11. **Data leakage là gì?** Là việc dùng dữ liệu chưa có lúc dự đoán hoặc đưa thông tin từ tập đánh giá vào bước học và chọn mô hình. N8 loại ngày giao thực tế và mọi biến liên quan đến Profit, đồng thời giới hạn mỗi lần fit theo thời gian.
12. **Vì sao chia theo thời gian?** Bài toán mô phỏng dùng quá khứ để gắn cờ các dòng tương lai. Train là 2014–2015, validation là 2016, test là 2017.
13. **Vì sao tránh random split?** Chia ngẫu nhiên có thể đưa dòng tương lai vào huấn luyện và phân tán các dòng cùng đơn vào nhiều tập. N8 xác nhận cả Row ID và Order ID đều không trùng giữa các tập.
14. **Tuning làm thế nào?** Thử 10 giá trị K × 2 cách bỏ phiếu × 2 khoảng cách × 2 bộ biến. Chọn bằng F1 lớp lỗ trên validation 2016, dùng các tiêu chí phụ đã định trước khi hòa.
15. **Vì sao tránh chọn K bằng test?** Xem test để chỉnh K biến test thành dữ liệu dùng ra quyết định. N8 lưu cấu hình đã khóa trước khi fit lại và chấm 2017.
16. **Accuracy, Precision, Recall và F1 khác nhau thế nào?** Accuracy đo tỷ lệ dự đoán đúng chung. Precision đo tỷ lệ thật sự lỗ trong các dòng gắn cờ. Recall đo tỷ lệ dòng lỗ được phát hiện. F1 là trung bình điều hòa của Precision và Recall.
17. **ROC-AUC nói gì?** Với một dòng lỗ và một dòng không lỗ lấy ngẫu nhiên, ROC-AUC đo khả năng điểm của dòng lỗ cao hơn, tính nửa điểm khi hòa. N8 dùng điểm bỏ phiếu của lớp 1.
18. **False Negative có tác động gì?** Dòng thực sự lỗ không được gắn cờ nên có thể bỏ lỡ cơ hội rà soát. False Positive tạo thêm lượt rà soát cho dòng không lỗ. Bộ chính bỏ sót 164 trong 620 dòng lỗ và gắn cờ nhầm 32 dòng.
19. **Vì sao thử hai bộ biến?** Kiểm tra tác động của việc bỏ Weekday trong hợp đồng hiện hành. F1 validation tăng từ 0,8092 lên 0,8138 khi so cấu hình tốt nhất của từng bộ. Cả hai bộ được đánh giá trên cùng 3.312 dòng test.
20. **KNN khác Random Forest thế nào?** KNN lưu các dòng đã biến đổi và tính khoảng cách khi dự đoán. Random Forest huấn luyện nhiều cây, dự đoán bằng kết quả tổng hợp của các cây. Hai mô hình dùng cùng tập thời gian và trường nghiệp vụ, còn KNN chuẩn hóa biến số.
21. **Kết quả thực tế?** Bộ 15 biến được chọn trên validation với K=7, Manhattan và phiếu theo khoảng cách. Trên test, Accuracy 94,08%, Precision 93,44%, Recall 73,55%, F1 82,31%, ROC-AUC 96,19%, Average Precision 90,22%. Bộ 16 biến với K=5 đạt F1 81,58%. Baseline lớp phổ biến đạt Accuracy 81,28% và Recall lớp lỗ bằng 0.
22. **N9 sẽ dùng gì cho Power BI?** Hai CSV cục bộ có đúng RowID nguồn, ngày, nhãn thật, nhãn dự đoán và điểm lỗ. N9 có thể nối với FactSales theo RowID ở grain dòng bán hàng và lọc theo Model và FeatureSet. Trang Loss Prediction thuộc phạm vi N9.

[Báo cáo N8, minh chứng và lệnh tái lập](N8_KNN.md)
