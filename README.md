# Global Superstore: Text-to-SQL Copilot and Power BI Dashboard

Ask business questions in plain English. Gemini writes a read-only SQLite query, the app runs it on 51,290 Global Superstore rows and shows the SQL, the result and a chart. The same data is also explored in a two-page Power BI dashboard, which is rebuilt as an interactive Streamlit dashboard.

**Live demo:** https://superstore-sql-copilot.streamlit.app/

![Power BI overview](screenshots/overview.png)
![Power BI deep dive](screenshots/deep_dive.png)

## What the app does

| Page | What it does |
|---|---|
| Home | How it works, accuracy results and limitations |
| Ask a question | Type a question or click an example. Shows the generated SQL, the result table, an automatic chart and an optional AI summary |
| Dashboard | Overview and Deep Dive charts with Year, Market and Category filters. Works without an API key |
| Upload your CSV | Upload any CSV (first 200,000 rows) and ask questions about it |

Visitors paste their own Gemini API key in the sidebar. It is used only for that session and is never stored.

## Safety

- Only `SELECT` (or `WITH`) queries are allowed, and the database is opened in read-only mode.
- Queries that run longer than 10 seconds are stopped.
- Uploaded files live in memory for the session only.

## Dataset and key numbers

Global Superstore, 51,290 rows, orders from 2011 to 2014. Each row is an order line item, not an order, so orders and customers are counted with `COUNT(DISTINCT ...)`.

| Metric | Value |
|---|---|
| Total sales | 12,642,905 |
| Total profit | 1,467,457.29 |
| Profit margin | 11.61% |
| Unique orders | 25,035 |
| Unique customers | 4,873 |
| Average sales per order | 505.01 |

## How accurate is it?

Tested on 10 questions with known answers (5 baseline and 5 tricky). Full log in `test_results.txt`.

| Test | First attempt | After prompt fixes |
|---|---|---|
| Baseline (5 questions) | 4 / 5 | 5 / 5 |
| Tricky (5 questions) | 3 / 5 | 5 / 5 |
| Overall | 7 / 10 (70%) | 10 / 10 (100%) |

What went wrong and how it was fixed:

- The model counted rows instead of unique orders. Orders by priority came out as Medium 29,433 instead of 14,484. Fixed by adding dataset rules to the prompt (use `COUNT(DISTINCT Order_ID)`).
- "Average sales per order" came out as 246.50 instead of 505.01 because it averaged per row. Fixed the same way.
- Ranking queries sometimes left out the ranking metric from the result. Fixed with an explicit prompt instruction.

Important: the fixes were made on these same 10 questions, so 10 / 10 is optimistic. The generated SQL is always shown so a human can check it on new questions.

## Power BI dashboard (two pages)

**Overview:** KPI cards (sales, profit, orders, customers, margin, average per order), sales by year, sales by market, sales by category, profit by sub-category (loss-making items in red) and top 10 countries by profit. Slicers for Year, Market and Category.

**Deep Dive:** profit by discount band, profit margin by category and market, top 10 customers, orders by ship mode and a key insights box.

Key findings from the Deep Dive:

1. Discounts above 20% lose money: the 20% to 40% band loses about 0.2M and the above 40% band about 0.6M, wiping out roughly a third of the 2.3M earned in the bands up to 20%.
2. Margins vary a lot by market: Canada earns about 25% to 28% in every category but is the smallest market. The US earns only 2.5% on Furniture, and EMEA stays between 5% and 6% in every category.
3. Profit is spread out: the top 10 customers bring only about 73K of the 1.47M profit (around 5%). Standard Class carries about 60% of all orders.

## Limitations

- Gemini can still write wrong SQL on new questions. Always read the SQL shown on screen.
- The accuracy test is small (10 questions) and the prompt was tuned on the same questions.
- The dashboard insights are written for the full dataset. The filters change the charts, not the insights text.
- Uploaded files are limited to the first 200,000 rows and column names are cleaned so they work in SQL.
- On the free Gemini tier the model can be busy or out of quota. The app then shows a clear message.

## Tech stack

Python, SQLite, Streamlit, Plotly, pandas, Gemini API (`google-genai`) with a primary and a fallback model, Power BI.

## Files

| File | Purpose |
|---|---|
| `app.py` | Streamlit app (4 pages) |
| `ask.py` | Gemini text-to-SQL, safe query runner and CSV upload helpers |
| `superstore.db` | SQLite database used by the app |
| `requirements.txt`, `.streamlit/config.toml` | Dependencies and dark theme |
| `test_results.txt` | Accuracy test log |
| `project7_dashboard_v2.pbix` | Power BI dashboard (two pages) |
| `screenshots/` | Dashboard screenshots |
| `load.py`, `analysis.py`, `q.py`, `q2.py` | Helper scripts: loading the CSV into SQLite and reference queries |

## Run it locally

```
pip install -r requirements.txt
set GEMINI_API_KEY=your_key_here
python -m streamlit run app.py
```

The Dashboard works without a key. You can also paste the key in the app sidebar instead of setting it.