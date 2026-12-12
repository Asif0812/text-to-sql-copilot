import re
import time
import sqlite3
import pandas as pd
from google import genai

DB_PATH = "superstore.db"
MODELS = ["gemini-3.5-flash-lite", "gemini-3.8-flash"]
QUERY_TIME_LIMIT = 10  # seconds

SCHEMA = """
Table: orders
Columns:
Category, City, Country, Customer_ID, Customer_Name, Discount, Market,
Order_Date, Order_ID, Order_Priority, Product_ID, Product_Name, Profit,
Quantity, Region, Row_ID, Sales, Segment, Ship_Date, Ship_Mode,
Shipping_Cost, State, Sub_Category, Year, Market2, weeknum
"""

SUPERSTORE_RULES = """- Each row is one order line item, NOT one order. One Order_ID appears in many rows.
- Whenever the question asks about "orders" or "number of orders", use COUNT(DISTINCT Order_ID). Never use COUNT(*) for orders.
- For "customers" use COUNT(DISTINCT Customer_ID).
- "Average sales per order" = SUM(Sales) * 1.0 / COUNT(DISTINCT Order_ID). Never use AVG(Sales) for this."""

UPLOAD_RULES = """- The table is called data. Each row is one record.
- Use SQLite syntax only. Dates are stored as text.
- Use the exact column names given in the schema."""


def ask_llm(prompt: str, api_key: str = None) -> str:
    last_error = None
    for model_name in MODELS:
        for attempt in range(2):
            try:
                client = genai.Client(api_key=api_key) if api_key else genai.Client()
                res = client.models.generate_content(model=model_name, contents=prompt)
                if res.text:
                    print(f"Answered by: {model_name}")
                    return res.text.strip()
            except Exception as e:
                msg = str(e)
                if "API_KEY_INVALID" in msg or "API key not valid" in msg:
                    raise ValueError("Gemini API key galat hai. Key dobara check karo.") from e
                if isinstance(e, ValueError) and "key" in msg.lower():
                    raise ValueError("Gemini API key nahi mili. Sidebar me apni key paste karo.") from e
                last_error = e
                print(f"Retry {attempt + 1}/2 ({model_name})...")
                print("   Error:", msg[:200])
                time.sleep(3)
    raise RuntimeError("Gemini abhi busy ya quota khatam hai, thodi der baad try karo.")


def clean_sql(text: str) -> str:
    sql = text.replace("```sql", "").replace("```", "").strip()
    return sql.rstrip(";").strip()


def get_sql(question: str, schema: str = SCHEMA, rules: str = SUPERSTORE_RULES, api_key: str = None) -> str:
    prompt = f"""
Convert the user question into a single SQLite SELECT query using ONLY this schema:
{schema}
Dataset rules:
{rules}
Return ONLY raw SQL. No markdown, no explanation.
Always include the metric columns you rank or sort by (for example SUM(Profit)) in the SELECT list with a clear alias.
Question: {question}
"""
    return clean_sql(ask_llm(prompt, api_key))


def run_query(sql: str, con=None) -> pd.DataFrame:
    s = sql.strip().lower()
    if not (s.startswith("select") or s.startswith("with")):
        raise ValueError("Only SELECT queries are allowed.")
    own = con is None
    if own:
        con = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    start = time.time()

    def guard():
        return 1 if time.time() - start > QUERY_TIME_LIMIT else 0

    con.set_progress_handler(guard, 100000)
    try:
        con.execute("PRAGMA query_only = ON")
        return pd.read_sql(sql, con)
    except Exception as e:
        if "interrupted" in str(e).lower():
            raise TimeoutError("Query bahut slow thi, isliye band kar di gayi.") from e
        raise
    finally:
        con.set_progress_handler(None, 0)
        if own:
            con.close()


def get_summary(question: str, df: pd.DataFrame, api_key: str = None) -> str:
    prompt = f"""
Give a short 2-line business summary for this question based on the table below.
Question: {question}
Data:
{df.head(15).to_string(index=False)}
"""
    try:
        return ask_llm(prompt, api_key)
    except Exception:
        return "Summary temporarily unavailable (SQL & Data result above is accurate)."


# ---------- Helpers for the "Upload your CSV" page ----------

def clean_columns(df: pd.DataFrame) -> pd.DataFrame:
    seen, new_cols = {}, []
    for c in df.columns:
        name = re.sub(r"[^0-9a-zA-Z]+", "_", str(c)).strip("_") or "col"
        if name[0].isdigit():
            name = "c_" + name
        if name in seen:
            seen[name] += 1
            name = f"{name}_{seen[name]}"
        else:
            seen[name] = 0
        new_cols.append(name)
    out = df.copy()
    out.columns = new_cols
    return out


def build_upload_db(df: pd.DataFrame):
    con = sqlite3.connect(":memory:", check_same_thread=False)
    df.to_sql("data", con, index=False)
    return con


def describe_table(df: pd.DataFrame, max_cols: int = 60) -> str:
    lines = ["Table: data", "Columns:"]
    for c in list(df.columns)[:max_cols]:
        s = df[c]
        if pd.api.types.is_integer_dtype(s):
            t = "INTEGER"
        elif pd.api.types.is_float_dtype(s):
            t = "REAL"
        else:
            t = "TEXT"
        line = f"- {c} ({t})"
        if t == "TEXT":
            vals = s.dropna().astype(str).unique()
            if 0 < len(vals) <= 12:
                line += " values: " + ", ".join(vals[:12])
        lines.append(line)
    lines.append("Sample rows:")
    lines.append(df.head(3).to_string(index=False)[:1500])
    return "\n".join(lines)


if __name__ == "__main__":
    q = input("Question pucho: ")
    sql = get_sql(q)
    print("\nSQL:\n" + sql)
    df = run_query(sql)
    print("\nResult:\n" + df.head(15).to_string(index=False))
    print("\nSummary:\n" + get_summary(q, df))