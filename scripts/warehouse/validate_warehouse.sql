-- Read-only handoff checks. Run in SuperstoreDW on the receiving instance.
SET NOCOUNT ON;
SELECT COUNT(*) SalesLines, COUNT(DISTINCT RowID) UniqueRowIDs,
 COUNT(DISTINCT OrderID) Orders, COUNT(DISTINCT CustomerKey) Customers,
 SUM(Sales) Sales, SUM(Profit) Profit, SUM(Quantity) Quantity,
 SUM(CONVERT(int,IsLoss)) LossLines,
 ROUND(100.0*SUM(CONVERT(int,IsLoss))/NULLIF(COUNT(*),0),2) LossRatePercent,
 ROUND(100.0*SUM(Profit)/NULLIF(SUM(Sales),0),2) ProfitMarginPercent,
 ROUND(SUM(Sales)/NULLIF(COUNT(DISTINCT OrderID),0),4) AverageOrderValue,
 ROUND(100.0*AVG(Discount),2) AverageDiscountPercent
FROM dbo.FactSales;
SELECT 'DimDate' TableName, COUNT(*) Rows FROM dbo.DimDate
UNION ALL SELECT 'DimProduct',COUNT(*) FROM dbo.DimProduct
UNION ALL SELECT 'DimCustomer',COUNT(*) FROM dbo.DimCustomer
UNION ALL SELECT 'DimGeography',COUNT(*) FROM dbo.DimGeography
UNION ALL SELECT 'DimShipMode',COUNT(*) FROM dbo.DimShipMode
UNION ALL SELECT 'DimDiscount',COUNT(*) FROM dbo.DimDiscount
UNION ALL SELECT 'SalesRaw',COUNT(*) FROM stg.SalesRaw;
SELECT COUNT(*) InvalidIsLoss FROM dbo.FactSales
WHERE IsLoss <> CASE WHEN Profit<0 THEN 1 ELSE 0 END;
SELECT COUNT(*) OrphanRows FROM dbo.FactSales f
LEFT JOIN dbo.DimDate d ON d.DateKey=f.DateKey
LEFT JOIN dbo.DimProduct p ON p.ProductKey=f.ProductKey
LEFT JOIN dbo.DimCustomer c ON c.CustomerKey=f.CustomerKey
LEFT JOIN dbo.DimGeography g ON g.GeographyKey=f.GeographyKey
LEFT JOIN dbo.DimShipMode s ON s.ShipModeKey=f.ShipModeKey
LEFT JOIN dbo.DimDiscount x ON x.DiscountKey=f.DiscountKey
WHERE d.DateKey IS NULL OR p.ProductKey IS NULL OR c.CustomerKey IS NULL
 OR g.GeographyKey IS NULL OR s.ShipModeKey IS NULL OR x.DiscountKey IS NULL;
SELECT name,is_disabled,is_not_trusted FROM sys.foreign_keys
WHERE parent_object_id=OBJECT_ID('dbo.FactSales');
SELECT MIN(FullDate) FirstDate,MAX(FullDate) LastDate,COUNT(*) CalendarDays
FROM dbo.DimDate;
SELECT TOP (8) RunID,Status,RowsRead,RowsLoaded,RowsRejected,StartedAt,FinishedAt
FROM etl.LoadRun ORDER BY RunID DESC;
