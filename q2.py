import sqlite3, pandas as pd
con = sqlite3.connect("superstore.db")

queries = {
"T1 Total sales in 2013": "SELECT ROUND(SUM(Sales),2) AS total_sales FROM orders WHERE Year = 2013",
"T2 Average sales per order": "SELECT ROUND(SUM(Sales)*1.0/COUNT(DISTINCT Order_ID),2) AS avg_per_order FROM orders",
"T3 Unique customers": "SELECT COUNT(DISTINCT Customer_ID) AS customers FROM orders",
"T4 Market with highest profit": "SELECT Market, ROUND(SUM(Profit),2) AS profit FROM orders GROUP BY Market ORDER BY profit DESC LIMIT 1",
"T5 Orders by priority": "SELECT Order_Priority, COUNT(DISTINCT Order_ID) AS orders FROM orders GROUP BY Order_Priority ORDER BY orders DESC",
}

for name, q in queries.items():
    print("\n" + name)
    print(pd.read_sql(q, con).to_string(index=False))