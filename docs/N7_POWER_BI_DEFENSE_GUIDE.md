# Hướng dẫn bảo vệ N7

## Trình bày các trang

| Trang | Cách trình bày | Kết quả và quyết định |
| --- | --- | --- |
| Executive Overview | Mở sáu KPI toàn kỳ. Dùng Year và Category để chuyển sang Furniture năm 2017. Dùng thanh Region, Category và đường thời gian để chuyển từ tổng quan sang vấn đề cần điều tra. | Toàn kỳ Sales 2.297.200,8603 và Profit 286.397,0217. Furniture 2017 có 564 đơn và 403 khách, doanh thu 215.387,2692 và lợi nhuận 3.018,3913. |
| Sales & Profit Trends | YearMonth và YearQuarter định vị đúng năm. Đường Sales cho thấy diễn biến, cột Profit cho so sánh từng quý, combo so sánh Sales/Profit theo năm. Thanh xếp hạng BQ01–02 cho thấy kỳ dẫn đầu. Matrix thời gian đối chiếu Pivot. | Tháng 11/2017 dẫn đầu Sales, quý 4/2016 dẫn đầu Profit. Dùng hai chỉ tiêu để lập kế hoạch bán hàng và lợi nhuận. |
| Product Performance | Cột Category so sánh Sales và Profit theo từng nhóm. Thanh SubCategory thể hiện Profit Margin ở hai phía mốc 0. Matrix mở Furniture → Tables và đọc Loss Rate cùng khối lượng. | Technology dẫn đầu Sales, Tables có 203/319 dòng lỗ. Xem lại định giá, chiết khấu và chi phí của nhóm Tables. |
| Geography & Customers | Cột Region dùng Profit Margin, thanh State dùng Loss Lines, cột Segment dùng Profit. Cặp cột và bảng theo ShipMode cho xem hạng và số đơn chính xác. | West 14,94%, Texas 486 dòng lỗ, Consumer đóng góp lợi nhuận cao nhất. Standard Class có 2.994 đơn. Ưu tiên điều tra Texas và lập công suất giao hàng. |
| Discount & Loss Analysis | Xem bốn DiscountGroup theo DiscountGroupSort. Đọc Loss Rate và xem số dòng trong tooltip. So Profit và Margin, rồi đọc bảng Furniture với Total Profit âm theo nhóm. | Hai nhóm chiết khấu cao có tổng Profit âm trong Furniture. Dùng kết quả để đặt câu hỏi kiểm tra chính sách giá và các yếu tố khác. |
| Excel Reconciliation | Chỉ ra Year = 2017. So từng ô Category × Region, các tổng và cột Sales cùng phạm vi. Trình bày thêm Time Matrix trên Trends và cặp Ship Mode trên Geography. | Đọc mẫu Furniture năm 2017 với Loss Rate 235/686 = 34,26%. Khi nhận Pivot của Quân, so từng ô và tổng từ cùng filter context. |
| N6 - Model Validation | Mở trang kỹ thuật nếu được hỏi về dữ liệu import, số dòng và các measure. | Trình bày SQL–DAX và kết quả chạy lại N6 để giải thích niềm tin vào số liệu. |

## Câu hỏi thường gặp

**Star Schema là gì?** FactSales ở grain một dòng bán hàng. Sáu dimension cung cấp ngày, sản phẩm, khách, địa lý, giao hàng và chiết khấu. Khóa dimension nằm phía một, khóa ngoại fact nằm phía nhiều. Filter đi từ dimension xuống fact.

**Tại sao dùng ProductKey?** Kho tạo khóa đại diện theo grain sản phẩm đã thống nhất. ProductID nghiệp vụ có thể lặp giữa các bản ghi sản phẩm. Join bằng ProductKey tránh làm sai cardinality.

**Measure tường minh có ích gì?** DAX định nghĩa công thức có tên, định dạng và ngữ cảnh. Ví dụ `[Total Orders]` dùng `DISTINCTCOUNT(FactSales[OrderID])`. Implicit measure là phép tổng hợp mà visual tự tạo theo cột được kéo vào.

**Filter context và slicer liên quan thế nào?** Đặt Year và Category lọc hai dimension, rồi relationship truyền phạm vi xuống FactSales. Measure được đánh giá lại cho từng ô Matrix, visual và grand total. Các visual đối chiếu cố định có cấu hình phạm vi và tương tác riêng.

**Tại sao tổng đơn và tỷ lệ cần tính lại?** OrderID lặp theo dòng bán hàng. Grand total đếm tập OrderID distinct trong phạm vi tổng. Profit Margin dùng tổng Profit chia tổng Sales. Loss Rate dùng Loss Lines chia Sales Lines. DAX `DIVIDE` trả BLANK khi mẫu số bằng 0 hoặc rỗng.

**Drill-down, expand và Matrix khác nhau thế nào?** Drill-down chuyển mức đang phân tích. Expand giữ mục cha và hiển thị các hàng con, ví dụ 2017 → 20174 → 201711. Matrix giữ hàng, cột, các subtotal và grand total để so Pivot.

**Vì sao SQL, DAX, SSAS và Excel có thể khớp?** Cùng nguồn đã xử lý, cùng grain, measure, bộ lọc và quy tắc subtotal sẽ cho kết quả tương đương. Power BI dùng DAX trên tabular model, MDX truy vấn cấu trúc đa chiều của SSAS và Excel Pivot đọc Cube. Khi có sai lệch, kiểm tra thời điểm refresh/process, tập lọc và phép tổng hợp trước.

**Đã nghiệm thu đến đâu?** N7 có 458 giá trị khớp SQL–DAX và 10 câu nghiệp vụ được đối chiếu toàn nhóm. N6 chạy lại 189 kiểm tra. So sánh trực tiếp với Pivot/SSAS của Quân cần đầu ra tương ứng. N7 trình bày dữ liệu lịch sử. Dự đoán dòng lỗ thuộc giai đoạn tích hợp ML sau khi so sánh KNN và Random Forest.
