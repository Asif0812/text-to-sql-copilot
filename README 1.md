# Talk to Your Data: Text-to-SQL Analytics Copilot

Ask business questions in plain English and get the SQL, the result table and a chart back. Built on the Global Superstore dataset with Python, SQLite, Gemini API, Streamlit and Power BI. No machine learning model is trained; the project uses prompt engineering and SQL.

## Problem

Business users want quick answers from data but cannot write SQL. This project lets them type a question like "Top 5 countries by profit" and returns a verified SQL query, the result and a chart. The main goal was to test how reliable an LLM is at writing SQL, and to improve it with measured fixes.

## Tech stack

| Area | Tools |
|---|---|
| Data and SQL | SQLite, SQL (aggregations, GROUP BY, DISTINCT counts) |
| Python | pandas, sqlite3 |
| GenAI | Gemini API (google-genai) with model fallback |
| App | Streamlit |
| BI | Power BI Desktop |

## Dataset

Global Superstore: 51,290 order lines, 26 columns, 2011 to 2014, 7 markets, 147 countries. Each row is one order line item, not one order.

Reference results computed directly in SQL: total sales 12,642,905, total profit 1,467,457.29, 25,035 unique orders, 4,873 unique customers, average sales per order 505.01. Tables is the only loss-making sub-category (profit -64,083.39).

## How it works

1. The user types a question in the Streamlit app.
2. The prompt sends the table schema and dataset rules to Gemini, which returns one SELECT query.
3. The query is checked (only SELECT or WITH allowed) and run on a read-only SQLite connection.
4. The app shows the SQL, the result table, an automatic bar chart and an optional AI summary.

Safety and reliability features:
- Read-only database connection, so a bad query cannot change data.
- Only SELECT/WITH statements are allowed.
- Fallback across two Gemini models with retries when one is busy or out of quota.
- Optional AI summary, so SQL and data still work if the summary call fails.

## Accuracy test

Every question was checked against answers computed with hand-written SQL.

| Test | First attempt | After prompt fixes |
|---|---|---|
| Baseline (5 questions) | 4 / 5 | 5 / 5 |
| Advanced (5 tricky questions) | 3 / 5 | 5 / 5 |
| Overall (10 questions) | 7 / 10 (70%) | 10 / 10 |

Failures found and how they were fixed:
- "Top 5 countries by profit" returned names without the profit values. Fix: instruct the model to always include the ranking metric in the SELECT list.
- "Average sales per order" returned 246.50 (per row) instead of 505.01 (per order). Fix: tell the model that each row is a line item and to use COUNT(DISTINCT Order_ID).
- "Total orders by order priority" counted rows (Medium 29,433) instead of unique orders (Medium 14,484). Same fix as above.

Full question list and results are in `test_results.txt`.

## Power BI dashboard

The same dataset is also visualized in `project7_dashboard.pbix`: 6 KPI cards (sales, profit, margin, orders, customers, average per order), 5 charts (Sales by Year, Sales by Market, Sales by Category, Profit by Sub-Category, Top 5 Countries by Profit) and Year and Market slicers. Dashboard KPIs match the SQL reference numbers above.

![Dashboard](dashboard.png)

## Project structure

```
load.py                  Loads the CSV into SQLite (superstore.db)
q.py, q2.py              Reference SQL queries (expected answers)
analysis.py              Data quality checks (missing, duplicates, invalid values)
ask.py                   Text-to-SQL logic (prompt, models, safe query runner)
app.py                   Streamlit app
test_results.txt         Accuracy test log
project7_dashboard.pbix  Power BI dashboard
```

## Run it locally

1. Download the Global Superstore dataset (for example from Kaggle) and place the CSV in the project folder.
2. Install packages: `pip install pandas streamlit google-genai`
3. Build the database: `python load.py`
4. Set your Gemini API key as an environment variable (Windows: `set GEMINI_API_KEY=your_key`). Never commit the key.
5. Start the app: `python -m streamlit run app.py`

## Limitations

- The 10-question test is small, and the prompt fixes were made on the same questions that failed, so the 10/10 score is optimistic. A fresh set of unseen questions is the next test.
- The LLM can still write wrong SQL for ambiguous questions, so users should read the generated SQL.
- Free-tier Gemini limits can cause busy or quota errors; the fallback reduces but does not remove them.
- The dataset rules in the prompt are written for this one table.

## Next steps

- Test on 20 or more unseen questions and report accuracy separately.
- Add support for date-based questions (month and quarter trends).
- Add an automatic SQL check that compares results with known reference queries.
- Deploy the app online.

## Author

Asif Raza | Data Analyst | SQL, Python, Power BI, Excel, GenAI
