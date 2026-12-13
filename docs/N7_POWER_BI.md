# N7 Power BI dashboard

Power BI Desktop 2.160.1233.0 mở dự án tại `deliverables/powerbi/Superstore_BI/Superstore_BI.pbip`. Power BI dùng Import từ bảy bảng `dbo` trong `SuperstoreDW` qua Windows Authentication. Hai thư mục `.Report` và `.SemanticModel` đi cùng PBIP. N7.1 do người dùng tạo thủ công. Các trang còn lại được thiết kế với hỗ trợ tự động hóa PBIR và kiểm tra bằng Desktop Bridge. [Định nghĩa mô hình và KPI N6](N6_POWER_BI.md).

## Trang và bộ lọc

| Trang | Nội dung và trường dữ liệu | Ngữ cảnh |
| --- | --- | --- |
| 01 - Executive Overview | Sáu KPI Sales, Profit, Orders, Customers, Loss Rate và Profit Margin. Profit theo Region, Sales theo Category, Sales/Profit theo thời gian và Loss Rate theo Category. | Year, Region, Category. Trang mở đầu và thiết kế thủ công được giữ nguyên. |
| 02 - Sales & Profit Trends | Sales theo YearMonth, Profit theo YearQuarter, cột Sales và đường Profit theo Year, hai bar chart xếp hạng BQ01–02. Matrix Year → YearQuarter → YearMonth dùng Sales và Profit. | Year, Region, Category tác động đến KPI và biểu đồ. Matrix giữ phạm vi mọi năm để kiểm tra `Sales_Profit_By_Time`. |
| 03 - Product Performance | BQ05 Sales theo Category, Profit theo Category, Profit Margin theo SubCategory, BQ06 Matrix Category → SubCategory với Loss Rate, Sales Lines và Loss Lines. Matrix chi tiết bổ sung Sales, Profit, Margin, Loss Rate và Quantity. | Year, Region, Category. ProductKey liên kết dimension với fact, hỗ trợ drill Category → SubCategory → ProductName. |
| 04 - Geography & Customers | BQ03 Margin theo Region, BQ04 Loss Lines theo State có Region trong tooltip, BQ09 Profit theo Segment và BQ10 cột cùng bảng Orders theo ShipMode. | Year, Region, Segment. Hai visual Ship Mode giữ mọi năm và hiện đủ 4 phương thức. Tổng lấy từ measure distinct count. |
| 05 - Discount & Loss Analysis | Loss Lines, Loss Rate, Average Discount, Profit và Margin. BQ07 Loss Rate theo DiscountGroup, đồ thị Profit và Margin, Matrix Category × Discount Group và bảng BQ08. | Year, Region, DiscountGroup. BQ08 giữ Furniture, mọi năm/vùng và lọc tổng Profit âm trên từng nhóm sau tổng hợp. |
| Excel Reconciliation | Matrix Category × Region có Sales, Profit, Loss Rate và các tổng. Cột nhóm Sales theo Category và Region kế bên. | Cả trang khóa Year = 2017. Tỷ lệ ở các tổng dùng `Loss Lines / Total Sales Lines` trong chính ngữ cảnh tổng. |
| N6 - Model Validation | Trang kỹ thuật để kiểm tra model, KPI, Category và bộ lọc. | Giữ nguyên định nghĩa trang và chuyển tab về cuối. |

Các trang phân tích dùng canvas 1920 × 1080, đầu trang navy, chữ trắng, xanh dương cho Sales, xanh lá cho Profit và đỏ cho Loss hoặc giá trị lợi nhuận âm. Tỷ lệ hiển thị hai chữ số thập phân. Minh chứng đối chiếu tiền giữ bốn chữ số thập phân. Year dùng định dạng `0` và YearMonth là trục categorical. Dùng tab gốc để điều hướng các trang.

## Trả lời mười câu nghiệp vụ

| Mã | Kết quả đã đối chiếu | Ứng dụng |
| --- | --- | --- |
| BQ01 | Tháng 11/2017, Sales 118447.8250. | Lập kế hoạch dự trữ và năng lực bán hàng cho kỳ cao điểm. |
| BQ02 | Quý 4/2016, Profit 38139.8593. | Rà cả doanh thu và lợi nhuận khi đánh giá hiệu quả theo kỳ. |
| BQ03 | West, Profit Margin 14,94%. | Dùng tỷ suất để so hiệu quả theo vùng. |
| BQ04 | Texas, 486 dòng bán lỗ. | Ưu tiên xem các giao dịch lỗ tại Texas. |
| BQ05 | Technology, Sales 836154.0330. | Cân đối tồn kho với mức đóng góp doanh thu và lợi nhuận từng ngành hàng. |
| BQ06 | Furniture → Tables, 203/319 dòng, Loss Rate 63,64%. | Rà giá bán, chiết khấu và chi phí đối với Tables. |
| BQ07 | 0%, (0%, 20%], (20%, 40%], > 40% lần lượt có Loss Rate 0,00%, 13,75%, 90,22%, 100,00%. | Xem tỷ lệ cùng số dòng khi đánh giá ngưỡng chiết khấu. |
| BQ08 | Furniture có tổng Profit âm ở (20%, 40%] = -29273.8514 và > 40% = -25203.9047. | Rà hiệu quả của hai nhóm chiết khấu trong Furniture. |
| BQ09 | Consumer, Profit 134119.2092. | Cân đối nguồn lực dựa trên đóng góp lợi nhuận của từng phân khúc. |
| BQ10 | Standard Class 2.994 đơn. Toàn bộ 5.009 đơn distinct. | Chuẩn bị công suất cho phương thức giao phổ biến. |

Phạm vi bảng trên là 2014–2017. BQ08 có bộ lọc Furniture cố định. Kết quả chiết khấu mô tả các giao dịch lịch sử và chỉ ra nơi cần kiểm tra thêm. [Ma trận truy vết BQ01–10](../evidence/power_bi/N7_08_Business_Question_Validation.csv).

## Nghiệm thu và đối chiếu Excel

Refresh chạy trong Power BI Desktop với Windows Authentication. SQL SELECT trên kho và DAX qua MCP chỉ đọc cho **458/458** giá trị N7, kể cả các nhóm thấp hơn hạng đầu, totals và subtotal. Bộ kiểm thử N6 chạy lại **189/189** PASS, gồm 108 KPI ở 9 ngữ cảnh, 7 bảng Import, 6 relationship active một-nhiều, 11 measure, 3 hierarchy, metadata và dòng mồ côi. N6 có ngữ cảnh rỗng Year = 2017 và YearMonth = 201601, trả BLANK cho các KPI. MCP mở và giải tuần tự hóa thư mục TMDL thành công. Dung sai tiền 0,00005, tỷ lệ 10⁻¹², số đếm đúng tuyệt đối.

| Sheet của Quân | Visual Power BI | Checkpoint SQL–DAX |
| --- | --- | --- |
| `Sales_Profit_By_Time` | Trends → Sales and Profit by Time | 201711: Sales 118447.8250, Profit 9690.1037. |
| `Category_Region` | Excel Reconciliation → Matrix và clustered column | Furniture 2017: Sales 215387.2692, Profit 3018.3913, 235/686 dòng lỗ, Loss Rate 34,26%, 403 khách và 564 đơn. So khớp cả 12 cặp Category × Region và các tổng. |
| `BQ10_Ship_Mode` | Geography & Customers → BQ10, cột và bảng | Standard Class 2994, Second Class 964, First Class 787, Same Day 264, grand total distinct 5009. |

Đã đối chiếu **86/86** giá trị đọc được trong ảnh MDX Cube Browser do Quân lưu trước đó. Ảnh BQ01 xác nhận thứ hạng đầu 201711 và chỉ hiển thị một phần doanh thu. Catalog SSAS cục bộ chỉ trả về `airbnb_ssas` nên chưa có phiên truy vấn live với `Superstore Sales`. Cần kết quả Cube đầy đủ và ba Pivot thực tế để so các mục còn lại theo đúng phạm vi. [Bảng đối chiếu chung](reconciliation.csv) giữ cột SSAS, MDX và Excel theo schema hiện có. [Chi tiết SQL–DAX N7](../evidence/power_bi/N7_SQL_DAX_Detail.csv) · [Chạy lại N6](../evidence/power_bi/N7_N6_Regressions.csv) · [Nghiệm thu cuối](../evidence/power_bi/N7_09_Final_Acceptance_Test.csv).

## Mở lại và bàn giao

1. Mở `Superstore_BI.pbip` trong Power BI Desktop. Giữ `.Report` và `.SemanticModel` cạnh tệp này. Trang Executive Overview là đích mở mặc định trong PBIR.
2. Nếu chuyển máy, dùng **Home → Transform data ▼ → Edit parameters**. Đặt `WarehouseServer` theo instance của người nhận và `WarehouseDatabase` theo tên database. Áp dụng thay đổi, chọn Windows Authentication bằng tài khoản được cấp quyền đọc, rồi **Refresh**.
3. Bản PBIX tại `deliverables/powerbi/Superstore_BI.pbix` được tạo qua **File → Save as → Browse this device**, rồi chọn **Power BI file (*.pbix)**. Đã xác minh tệp, toàn vẹn gói, dữ liệu Import và bảy định nghĩa trang. PBIP là nguồn chỉnh sửa và đã được đóng rồi mở lại thành công.
4. Để kiểm tra lại, chạy SQL và DAX lưu trong `deliverables/powerbi/N6_Validation` và `deliverables/powerbi/N7_Validation`. Mở năm trang, trang Excel và N6. Kiểm tra BQ08 khi đổi slicer và mở rộng Matrix thời gian đến 201711. Tên tệp minh chứng và kết quả thao tác nằm trong biên bản nghiệm thu.

Backup nguồn trước N7 tại `deliverables/powerbi/backups/N7_master_before_20261214_013337`, đã so hash 67 tệp. Checkpoint theo trang và ảnh cũ tại `deliverables/powerbi/backups/N7_page_checkpoints_20261214`. Dự án PBIP/PBIX và cache nằm ngoài Git. [Hướng dẫn bảo vệ N7](N7_POWER_BI_DEFENSE_GUIDE.md).

Power BI Desktop hiển thị đủ nhãn và hộp chọn mặc dù validator báo chiều cao dropdown nhỏ. Tổng cộng validator ghi 0 lỗi và 14 cảnh báo, trong đó có hai nhóm schema public chưa tải được từ các định nghĩa do Desktop ghi. Ảnh `N7_02A` ghi nhận kiểm thử lọc trước khi bổ sung màu đỏ theo dấu cho biểu đồ quý. Nội dung, số liệu và ngữ cảnh của ảnh giữ nguyên theo lần chụp.
