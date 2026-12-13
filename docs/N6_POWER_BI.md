# N6 Power BI semantic model và DAX

## Dự án và nguồn dữ liệu

Dự án chỉnh sửa được nằm tại `E:\project\BI-Superstore-Deliverables\powerbi\Superstore_BI\Superstore_BI.pbip`. Power BI Desktop 2.160.1233.0 mở và refresh dự án thành công trên máy Nguyên. N6 dùng Import từ `DESKTOP-03BTI4P\HOANGNGUYEN`, cơ sở dữ liệu `SuperstoreDW`, qua Windows Authentication. Repo hiện chưa ghi nhận yêu cầu bắt buộc Power BI dùng SSAS Cube. Nguồn kết nối cuối cùng dùng khi nộp vẫn theo xác nhận của giảng viên.

PBIP liên kết semantic model TMDL và report PBIR. Bảy phân vùng M đọc đúng bảy bảng dbo qua `Sql.Database(WarehouseServer, WarehouseDatabase)`. Thông tin xác thực được Power BI quản lý trên máy chạy. Cache và thiết lập cá nhân trong `.pbi` không đưa vào Git hoặc gói chia sẻ.

| Bảng đã refresh | Số dòng SQL và DAX |
| --- | ---: |
| `dbo.FactSales` | 9994 |
| `dbo.DimDate` | 1458 |
| `dbo.DimProduct` | 1894 |
| `dbo.DimCustomer` | 793 |
| `dbo.DimGeography` | 604 |
| `dbo.DimShipMode` | 4 |
| `dbo.DimDiscount` | 12 |

## Mô hình và metadata

`FactSales` có grain một sales line trong đơn hàng. Sáu relationship active, chiều lọc đơn từ dimension phía một sang fact phía nhiều, dùng các cặp cùng tên `DateKey`, `ProductKey`, `CustomerKey`, `GeographyKey`, `ShipModeKey`, `DiscountKey`. Khóa kỹ thuật được ẩn khỏi danh sách trường report. Sáu relationship đều có 0 dòng mồ côi và 0 blank member. `ProductID` giữ kiểu text theo nguồn và không tham gia relationship.

`Sales` và `Profit` dùng Fixed Decimal với bốn chữ số thập phân theo SQL. `Discount` là phân số dạng Fixed Decimal với định dạng phần trăm. Các khóa số, `RowID`, `Quantity`, `IsLoss` và thuộc tính năm/quý/tháng dùng số nguyên. `OrderID` và `CustomerID` là text. Mô hình dùng measure tường minh và các cột nguồn mặc định không tự tổng hợp.

`DimDate` được đánh dấu date table bằng `FullDate`. Auto Date/Time tắt. 1.458 ngày liên tục từ 2014-01-03 đến 2017-12-30. `Month`, `YearMonth` và `YearQuarter` sắp theo giá trị số. `DiscountGroup` dùng `DiscountGroupSort` thứ tự 1 đến 4, lần lượt 0%, (0%, 20%], (20%, 40%] và > 40%.

- Order Calendar gồm Year → Quarter → Month → FullDate.
- Product Drilldown gồm Category → SubCategory → ProductName.
- Geography Drilldown gồm Country → Region → State → City.

## Measure đã đối chiếu

| Measure | DAX | Toàn bộ dữ liệu |
| --- | --- | ---: |
| Total Sales | `SUM(FactSales[Sales])` | 2297200.8603 |
| Total Profit | `SUM(FactSales[Profit])` | 286397.0217 |
| Total Quantity | `SUM(FactSales[Quantity])` | 37873 |
| Total Orders | `DISTINCTCOUNT(FactSales[OrderID])` | 5009 |
| Total Customers | `DISTINCTCOUNT(FactSales[CustomerKey])` | 793 |
| Total Sales Lines | `COUNTROWS(FactSales)` | 9994 |
| Loss Lines | `SUM(FactSales[IsLoss])` | 1871 |
| Loss Rate | `DIVIDE([Loss Lines], [Total Sales Lines])` | 18.72123274% |
| Profit Margin | `DIVIDE([Total Profit], [Total Sales])` | 12.46721724% |
| Average Order Value | `DIVIDE(CONVERT([Total Sales], DOUBLE), [Total Orders])` | 458.614665661809 |
| Average Discount | `DIVIDE(CONVERT(SUM(FactSales[Discount]), DOUBLE), COUNT(FactSales[Discount]))` | 15.620272163298% |

`Total Customers` đếm khách có sales line trong ngữ cảnh lọc. SQL và DAX cùng xác minh `DimCustomer` có 793 dòng, 793 CustomerKey và 793 CustomerID, nên kết quả đếm khóa fact khớp distinct CustomerID nghiệp vụ. `Average Discount` là trung bình theo sales line, tính từ tổng discount và số discount có giá trị. Hai measure trung bình chỉ chuyển tử số tổng hợp sang Double trước phép chia để giữ độ chính xác tới bước hiển thị. Các tỷ lệ được tính lại trong từng bộ lọc và trả BLANK khi mẫu số rỗng hoặc bằng 0.

## Kết quả nghiệm thu

Power BI Desktop 2.160.1233.0 có thể ghi lại shortcut thiếu $schema và phiên bản schema report/visual chưa có ở URL công khai khi lưu. Tệp bàn giao đã được đưa về các schema công khai mà Report Authoring CLI xác thực được. Cần chạy lại validator sau các lần lưu tiếp theo.

Đã chạy truy vấn SQL chỉ đọc và các truy vấn DAX thực tế qua MCP ở chế độ chỉ đọc sau khi Desktop refresh. [Biên bản CSV](../evidence/power_bi/N6_07_Final_Acceptance_Test.csv) có **189 PASS, 0 FAIL**, gồm 108 đối chiếu giá trị ở chín ngữ cảnh và 81 kiểm tra bảng, relationship, metadata và chất lượng. Tiền dùng dung sai 0,00005, Average Order Value dùng 10⁻⁹, phần trăm dưới dạng phân số dùng 10⁻¹², và số đếm phải khớp tuyệt đối. Với ngữ cảnh không có dòng, đối chiếu SQL NULL với DAX BLANK. Truy vấn, kết quả thô và metadata ở `E:\project\BI-Superstore-Deliverables\powerbi\N6_Validation`.

| Bộ lọc | Sales lines | Orders | Customers | Sales | Profit | Loss rate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Toàn bộ | 9994 | 5009 | 793 | 2297200.8603 | 286397.0217 | 18.72% |
| Năm 2017 | 3312 | 1687 | 693 | 733215.2552 | 93439.2696 | 18.72% |
| Furniture | 2121 | 1764 | 707 | 741999.7953 | 18451.2728 | 33.66% |
| Furniture năm 2017 | 686 | 564 | 403 | 215387.2692 | 3018.3913 | 34.26% |
| Region West | 3203 | 1611 | 686 | 725457.8245 | 108418.4489 | 9.93% |
| Segment Consumer | 5191 | 2586 | 409 | 1161401.3450 | 134119.2092 | 19.32% |
| Discount Group 0% | 4798 | 2644 | 759 | 1087908.4700 | 320987.6032 | 0.00% |
| Standard Class | 5968 | 2994 | 774 | 1358215.7430 | 164088.7875 | 19.65% |
| Year 2017 + YearMonth 201601 | BLANK | BLANK | BLANK | BLANK | BLANK | BLANK |

Trang duy nhất `N6 - Model Validation` gồm năm card, biểu đồ cột ngang, bảng Category và hai slicer. Report CLI validate thành công với 0 lỗi, 0 cảnh báo. Desktop Bridge đã reload và chụp ảnh trang thật. Tương tác Desktop với năm 2017 rồi Furniture cho 564 đơn, 403 khách và doanh thu 215387.2692. Kiểm tra xong đã bỏ hai bộ lọc và lưu project.

## Chạy lại và bàn giao

1. Mở `Superstore_BI.pbip` cùng hai thư mục `.Report` và `.SemanticModel`.
2. Nếu khác máy, vào **Home → Transform data ▼ → Edit parameters**. Cập nhật `WarehouseServer` theo instance của người nhận và `WarehouseDatabase` nếu tên khác. Bấm **Apply changes**. Lần đầu, chọn Windows Authentication bằng tài khoản có quyền SELECT trên bảy bảng.
3. Chọn **Home → Refresh** và lưu. Nếu tệp bàn giao không có cache, bước refresh sẽ nạp dữ liệu vào model. Lần này đã kiểm tra tham số với instance của Nguyên. Người nhận cần xác minh lại kết nối bằng Windows của mình.
4. Dùng `N6_Reconcile_Warehouse.sql` để chạy baseline SQL, rồi chạy các tệp `N6_*.dax` trong DAX Query View hoặc qua MCP. Đối chiếu với CSV và `docs/reconciliation.csv`.

## Minh chứng

- [Nguồn SQL trong Power BI](../evidence/power_bi/N6_01_SQLServer_Connection.png), [số dòng đã import](../evidence/power_bi/N6_02_Imported_Tables.png) và [sơ đồ model](../evidence/power_bi/N6_03_Star_Schema_Model.png).
- [Biểu thức 11 measure](../evidence/power_bi/N6_04_DAX_Measures.png), [DAX toàn bộ dữ liệu](../evidence/power_bi/N6_05_KPI_Validation.png) và [tương tác Furniture năm 2017](../evidence/power_bi/N6_06_Filtered_KPI_Validation.png).
- [Ảnh biên bản nghiệm thu](../evidence/power_bi/N6_07_Final_Acceptance_Test.png) và [report không lọc](../evidence/power_bi/N6_08_Validation_Report.png).

Mốc này hoàn thành semantic model và trang kiểm tra N6. Việc đối chiếu SSAS, MDX và Excel dùng cùng bộ lọc khi chạy chéo. Mười câu nghiệp vụ sẽ được trình bày trong N7.
