import os
import sqlite3

import pandas as pd
import plotly.express as px
import streamlit as st

import ask

st.set_page_config(page_title="Talk to Your Data", layout="wide")

BLUE, PURPLE, AMBER, GREEN, RED = "#38BDF8", "#A78BFA", "#F59E0B", "#22C55E", "#EF4444"
EXAMPLES = [
    "What is the total sales and total profit?",
    "Show sales by market",
    "Top 5 countries by profit",
    "Average sales per order",
    "Total orders by order priority",
]
MAX_UPLOAD_ROWS = 200000


# ---------------- helpers ----------------

@st.cache_data(show_spinner=False)
def q(sql, params=()):
    con = sqlite3.connect(f"file:{ask.DB_PATH}?mode=ro", uri=True)
    try:
        return pd.read_sql(sql, con, params=list(params))
    finally:
        con.close()


def style(fig, height=330):
    fig.update_layout(template="plotly_dark", height=height, margin=dict(l=10, r=10, t=50, b=10),
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", showlegend=False)
    return fig


def sign_colors(df, col):
    return df[col].apply(lambda x: "Profit" if x >= 0 else "Loss")


def show_answer(question, api_key, schema, rules, con, want_summary):
    try:
        with st.spinner("SQL ban raha hai..."):
            sql = ask.get_sql(question, schema=schema, rules=rules, api_key=api_key)
        st.subheader("Generated SQL")
        st.code(sql, language="sql")
        df = ask.run_query(sql, con=con)
        st.subheader("Result")
        st.dataframe(df, hide_index=True)
        if df.shape[1] == 2 and 1 < df.shape[0] <= 50 and pd.api.types.is_numeric_dtype(df.iloc[:, 1]):
            fig = px.bar(df, x=df.columns[0], y=df.columns[1], color_discrete_sequence=[BLUE])
            st.plotly_chart(style(fig, 320))
        if want_summary:
            with st.spinner("Summary ban rahi hai..."):
                st.subheader("Summary")
                st.write(ask.get_summary(question, df, api_key))
    except Exception as e:
        st.error(f"Error: {e}")


def where_clause(years, markets, cats):
    clauses, params = [], []
    for col, vals in (("Year", years), ("Market", markets), ("Category", cats)):
        if vals:
            clauses.append(f"{col} IN ({','.join('?' * len(vals))})")
            params += list(vals)
    return (" WHERE " + " AND ".join(clauses)) if clauses else "", tuple(params)


# ---------------- sidebar ----------------

st.sidebar.title("Talk to Your Data")
page = st.sidebar.radio("Page", ["Home", "Ask a question", "Dashboard", "Upload your CSV"])
typed_key = st.sidebar.text_input("Gemini API key", type="password",
                                  help="Needed only for the Ask and Upload pages. Used for this session only, never stored.")
api_key = typed_key or os.environ.get("GEMINI_API_KEY")
st.sidebar.caption("Get a free key at aistudio.google.com. The Dashboard works without a key.")


# ---------------- pages ----------------

def page_home():
    st.title("Talk to Your Data: Superstore SQL Copilot")
    st.caption("Ask business questions in plain English. Gemini writes the SQL, SQLite runs it, you see the result.")
    st.markdown(
        """
**How it works**
1. You type a question, for example "Top 5 countries by profit".
2. Gemini turns it into one read-only SQLite `SELECT` query using the table schema and a few dataset rules.
3. The query runs on 51,290 Global Superstore rows (2011 to 2014). The SQL is always shown, so you can verify it.
4. Only `SELECT` is allowed and the database is opened read-only. Slow queries are stopped after 10 seconds.

**Pages**
- **Ask a question:** type or click an example.
- **Dashboard:** the Power BI dashboard rebuilt as an interactive app (works without an API key).
- **Upload your CSV:** ask questions about your own file.
"""
    )
    st.subheader("How accurate is it?")
    c1, c2, c3 = st.columns(3)
    c1.metric("First attempt", "7 / 10")
    c2.metric("After prompt fixes", "10 / 10")
    c3.metric("Rows in dataset", "51,290")
    with st.expander("What went wrong and what was fixed"):
        st.markdown(
            """
- The model counted rows instead of unique orders (`COUNT(*)` instead of `COUNT(DISTINCT Order_ID)`). Fixed with a dataset rule in the prompt.
- "Average sales per order" came out as 246.50 instead of 505.01 because it averaged per row. Fixed the same way.
- Ranking queries sometimes left out the metric column. Fixed with a prompt instruction.
- **Limitation:** the fixes were made on the same 10 questions, so 10 / 10 is optimistic. Always check the generated SQL on new questions.
"""
        )
    for name, cap in (("screenshots/overview.png", "Power BI: Overview"), ("screenshots/deep_dive.png", "Power BI: Deep Dive")):
        if os.path.exists(name):
            st.image(name, caption=cap)


def page_ask():
    st.title("Ask a question")
    st.write("Click an example or type your own question.")
    if "q_ask" not in st.session_state:
        st.session_state["q_ask"] = ""

    def set_q(text):
        st.session_state["q_ask"] = text

    cols = st.columns(len(EXAMPLES))
    for i, ex in enumerate(EXAMPLES):
        cols[i].button(ex, key=f"ex{i}", on_click=set_q, args=(ex,))
    question = st.text_input("Question", key="q_ask", placeholder="Show total sales by year")
    want_summary = st.checkbox("Add a short AI summary", value=False)
    if st.button("Ask") and question.strip():
        if not api_key:
            st.error("Paste your Gemini API key in the sidebar first.")
        else:
            show_answer(question, api_key, ask.SCHEMA, ask.SUPERSTORE_RULES, None, want_summary)


def page_dashboard():
    st.title("Dashboard")
    opts_y = q("SELECT DISTINCT Year FROM orders ORDER BY Year")["Year"].tolist()
    opts_m = q("SELECT DISTINCT Market FROM orders ORDER BY Market")["Market"].tolist()
    opts_c = q("SELECT DISTINCT Category FROM orders ORDER BY Category")["Category"].tolist()
    f1, f2, f3 = st.columns(3)
    years = f1.multiselect("Year", opts_y)
    markets = f2.multiselect("Market", opts_m)
    cats = f3.multiselect("Category", opts_c)
    w, p = where_clause(years, markets, cats)

    k = q(f"SELECT SUM(Sales) s, SUM(Profit) p, COUNT(DISTINCT Order_ID) o, COUNT(DISTINCT Customer_ID) c FROM orders{w}", p).iloc[0]
    if not k["o"]:
        st.warning("No data for this selection.")
        return
    c = st.columns(6)
    c[0].metric("Total sales", f"{k['s'] / 1e6:.2f}M")
    c[1].metric("Total profit", f"{k['p'] / 1e6:.2f}M")
    c[2].metric("Orders", f"{int(k['o']):,}")
    c[3].metric("Customers", f"{int(k['c']):,}")
    c[4].metric("Profit margin", f"{k['p'] / k['s'] * 100:.2f}%")
    c[5].metric("Avg sales per order", f"{k['s'] / k['o']:.2f}")

    tab1, tab2 = st.tabs(["Overview", "Deep Dive"])

    with tab1:
        a, b, d = st.columns(3)
        yr = q(f"SELECT Year, SUM(Sales) AS Sales FROM orders{w} GROUP BY Year ORDER BY Year", p)
        yr["Year"] = yr["Year"].astype(str)
        a.plotly_chart(style(px.line(yr, x="Year", y="Sales", markers=True, title="Total sales by year",
                                     color_discrete_sequence=[BLUE])))
        mk = q(f"SELECT Market, SUM(Sales) AS Sales FROM orders{w} GROUP BY Market ORDER BY Sales", p)
        b.plotly_chart(style(px.bar(mk, x="Sales", y="Market", orientation="h", title="Total sales by market",
                                    color_discrete_sequence=[BLUE])))
        ct = q(f"SELECT Category, SUM(Sales) AS Sales FROM orders{w} GROUP BY Category", p)
        d.plotly_chart(style(px.pie(ct, names="Category", values="Sales", hole=0.55, title="Total sales by category",
                                    color_discrete_sequence=[BLUE, PURPLE, AMBER])))
        e, f = st.columns(2)
        sc = q(f"SELECT Sub_Category, SUM(Profit) AS Profit FROM orders{w} GROUP BY Sub_Category ORDER BY Profit DESC", p)
        sc["Result"] = sign_colors(sc, "Profit")
        e.plotly_chart(style(px.bar(sc, x="Profit", y="Sub_Category", orientation="h", color="Result",
                                    title="Total profit by sub-category", color_discrete_map={"Profit": GREEN, "Loss": RED})
                             .update_yaxes(autorange="reversed"), 420))
        co = q(f"SELECT Country, SUM(Profit) AS Profit FROM orders{w} GROUP BY Country ORDER BY Profit DESC LIMIT 10", p)
        f.plotly_chart(style(px.bar(co, x="Profit", y="Country", orientation="h", title="Top 10 countries by profit",
                                    color_discrete_sequence=[GREEN]).update_yaxes(autorange="reversed"), 420))

    with tab2:
        a, b = st.columns(2)
        band_order = ["No discount", "Up to 10%", "10% to 20%", "20% to 40%", "Above 40%"]
        db = q(f"""SELECT CASE WHEN Discount = 0 THEN 'No discount' WHEN Discount <= 0.1 THEN 'Up to 10%'
                   WHEN Discount <= 0.2 THEN '10% to 20%' WHEN Discount <= 0.4 THEN '20% to 40%'
                   ELSE 'Above 40%' END AS Band, SUM(Profit) AS Profit FROM orders{w} GROUP BY Band""", p)
        db["Band"] = pd.Categorical(db["Band"], band_order, ordered=True)
        db = db.sort_values("Band")
        db["Result"] = sign_colors(db, "Profit")
        a.plotly_chart(style(px.bar(db, x="Band", y="Profit", color="Result", title="Profit by discount band",
                                    color_discrete_map={"Profit": GREEN, "Loss": RED})))
        hm = q(f"SELECT Category, Market, SUM(Profit) * 100.0 / SUM(Sales) AS Margin FROM orders{w} GROUP BY Category, Market", p)
        piv = hm.pivot(index="Category", columns="Market", values="Margin").round(1)
        fig = px.imshow(piv, aspect="auto", text_auto=True, title="Profit margin % (category x market)",
                        color_continuous_scale=[[0, RED], [0.5, "#334155"], [1, GREEN]], color_continuous_midpoint=0)
        b.plotly_chart(style(fig).update_layout(coloraxis_showscale=False))
        c1, c2 = st.columns(2)
        tc = q(f"SELECT Customer_Name, SUM(Profit) AS Profit FROM orders{w} GROUP BY Customer_Name ORDER BY Profit DESC LIMIT 10", p)
        c1.plotly_chart(style(px.bar(tc, x="Profit", y="Customer_Name", orientation="h", title="Top 10 customers by profit",
                                     color_discrete_sequence=[BLUE]).update_yaxes(autorange="reversed"), 380))
        sm = q(f"SELECT Ship_Mode, COUNT(DISTINCT Order_ID) AS Orders FROM orders{w} GROUP BY Ship_Mode ORDER BY Orders DESC", p)
        c2.plotly_chart(style(px.bar(sm, x="Orders", y="Ship_Mode", orientation="h", title="Orders by ship mode",
                                     color_discrete_sequence=[PURPLE]).update_yaxes(autorange="reversed"), 380))
        st.subheader("Key insights (full dataset, 2011 to 2014)")
        st.markdown(
            """
1. **Discounts above 20% lose money:** the 20% to 40% band loses about 0.2M and the above 40% band loses about 0.6M, wiping out roughly a third of the 2.3M earned in the three bands up to 20%.
2. **Margins vary a lot by market:** Canada earns about 25% to 28% in every category but is the smallest market (about 0.1M sales). The US, the third largest market, earns only 2.5% on Furniture, and EMEA stays between 5% and 6% in every category.
3. **Profit is spread out, not concentrated:** the top 10 customers together bring only about 73K of the 1.47M profit (around 5%). Standard Class carries about 60% of all orders (15.2K of roughly 25K).
"""
        )
        st.caption("The insights above were written from the full dataset. The filters only change the charts.")


@st.cache_resource(show_spinner=False)
def get_upload_db(key, _df):
    return ask.build_upload_db(_df)


def page_upload():
    st.title("Upload your CSV")
    st.write("Upload any CSV and ask questions about it. Your file is kept in memory for this session only.")
    f = st.file_uploader("CSV file", type="csv")
    if f is None:
        st.info("Upload a CSV to continue.")
        return
    try:
        df = pd.read_csv(f)
    except Exception as e:
        st.error(f"Could not read this file as CSV: {e}")
        return
    if df.empty:
        st.error("The file has no rows.")
        return
    if len(df) > MAX_UPLOAD_ROWS:
        st.warning(f"Large file: using the first {MAX_UPLOAD_ROWS:,} rows.")
        df = df.head(MAX_UPLOAD_ROWS)
    df = ask.clean_columns(df)
    st.success(f"{len(df):,} rows and {df.shape[1]} columns loaded. Column names are cleaned for SQL.")
    st.dataframe(df.head(10), hide_index=True)
    schema = ask.describe_table(df)
    con = get_upload_db(f"{f.name}-{f.size}", df)
    question = st.text_input("Ask a question about this file", key="q_upload")
    want_summary = st.checkbox("Add a short AI summary", value=False, key="sum_upload")
    if st.button("Ask", key="btn_upload") and question.strip():
        if not api_key:
            st.error("Paste your Gemini API key in the sidebar first.")
        else:
            show_answer(question, api_key, schema, ask.UPLOAD_RULES, con, want_summary)


{"Home": page_home, "Ask a question": page_ask, "Dashboard": page_dashboard,
 "Upload your CSV": page_upload}[page]()