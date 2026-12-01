import sqlite3, pandas as pd
con = sqlite3.connect("superstore.db")

queries = {
"1 Total sales/profit": "SELECT ROUND(SUM(Sales),2) AS sales, ROUND(SUM(Profit),2) AS profit FROM orders",
"2 Sales by market": "SELECT Market, ROUND(SUM(Sales),2) AS sales FROM orders GROUP BY Market ORDER BY sales DESC",
"3 Top 5 products": "SELECT Product_Name, ROUND(SUM(Sales),2) AS sales FROM orders GROUP BY Product_Name ORDER BY sales DESC LIMIT 5",
"4 Sales by category": "SELECT Category, ROUND(SUM(Sales),2) AS sales FROM orders GROUP BY Category ORDER BY sales DESC",
"5 Top 10 customers by profit": "SELECT Customer_Name, ROUND(SUM(Profit),2) AS profit FROM orders GROUP BY Customer_Name ORDER BY profit DESC LIMIT 10",
"6 Sales by year": "SELECT Year, ROUND(SUM(Sales),2) AS sales FROM orders GROUP BY Year ORDER BY Year",
"7 Loss-making sub-categories": "SELECT Sub_Category, ROUND(SUM(Profit),2) AS profit FROM orders GROUP BY Sub_Category HAVING SUM(Profit) < 0",
"8 Avg discount by segment": "SELECT Segment, ROUND(AVG(Discount),3) AS avg_discount FROM orders GROUP BY Segment",
"9 Avg shipping cost by mode": "SELECT Ship_Mode, ROUND(AVG(Shipping_Cost),2) AS avg_cost FROM orders GROUP BY Ship_Mode",
"10 Top 5 countries by profit": "SELECT Country, ROUND(SUM(Profit),2) AS profit FROM orders GROUP BY Country ORDER BY profit DESC LIMIT 5",
}

for name, q in queries.items():
    print("\n" + name)
    print(pd.read_sql(q, con).to_string(index=False))