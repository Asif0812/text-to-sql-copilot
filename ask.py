import time
import sqlite3
import pandas as pd
from google import genai

client = genai.Client()
DB_PATH = "superstore.db"
MODELS = ["gemini-3.5-flash-lite", "gemini-3.8-flash"]

SCHEMA = """
Table: orders
Columns:
Category, City, Country, Customer_ID, Customer_Name, Discount, Market,
Order_Date, Order_ID, Order_Priority, Product_ID, Product_Name, Profit,
Quantity, Region, Row_ID, Sales, Segment, Ship_Date, Ship_Mode,
Shipping_Cost, State, Sub_Category, Year, Market2, weeknum
"""

def ask_llm(prompt: str) -> str:
    for model_name in MODELS:
        for attempt in range(2):
            try:
                res = client.models.generate_content(model=model_name, contents=prompt)
                if res.text:
                    print(f"Answered by: {model_name}")
                    return res.text.strip()
            except Exception as e:
                print(f"Retry {attempt + 1}/2 ({model_name})...")
                print("   Error:", str(e)[:200])
                time.sleep(3)
    raise RuntimeError("Gemini abhi busy ya quota khatam hai, thodi der baad try karo.")

def get_sql(question: str) -> str:
    prompt = f"""
Convert the user question into a single SQLite SELECT query using ONLY this schema:
{SCHEMA}
Dataset rules:
- Each row is one order line item, NOT one order. One Order_ID appears in many rows.
- Whenever the question asks about "orders" or "number of orders", use COUNT(DISTINCT Order_ID). Never use COUNT(*) for orders.
- For "customers" use COUNT(DISTINCT Customer_ID).
- "Average sales per order" = SUM(Sales) * 1.0 / COUNT(DISTINCT Order_ID). Never use AVG(Sales) for this.
Return ONLY raw SQL. No markdown, no explanation.
Always include the metric columns you rank or sort by (for example SUM(Profit)) in the SELECT list with a clear alias.
Question: {question}
"""
    return ask_llm(prompt).replace("```sql", "").replace("```", "").strip()

def run_query(sql: str) -> pd.DataFrame:
    s = sql.strip().lower()
    if not (s.startswith("select") or s.startswith("with")):
        raise ValueError("Only SELECT queries are allowed.")
    con = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    try:
        return pd.read_sql(sql, con)
    finally:
        con.close()

def get_summary(question: str, df: pd.DataFrame) -> str:
    prompt = f"""
Give a short 2-line business summary for this question based on the table below.
Question: {question}
Data:
{df.head(15).to_string(index=False)}
"""
    try:
        return ask_llm(prompt)
    except Exception:
        return "Summary temporarily unavailable (SQL & Data result above is accurate)."

if __name__ == "__main__":
    q = input("Question pucho: ")
    sql = get_sql(q)
    print("\nSQL:\n" + sql)
    df = run_query(sql)
    print("\nResult:\n" + df.head(15).to_string(index=False))
    print("\nSummary:\n" + get_summary(q, df))