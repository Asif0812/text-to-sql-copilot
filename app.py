import pandas as pd
import streamlit as st
from ask import get_sql, run_query, get_summary

st.set_page_config(page_title="Talk to Your Data", layout="wide")
st.title("Talk to Your Data: Superstore SQL Copilot")
st.caption("Apna business sawaal English mein puchho")

question = st.text_input("Question", placeholder="Show total sales by year")
use_summary = st.checkbox("AI summary bhi chahiye (Gemini busy ho to slow ho sakta hai)", value=False)

if st.button("Ask") and question.strip():
    try:
        with st.spinner("SQL ban raha hai..."):
            sql = get_sql(question)
        st.subheader("Generated SQL")
        st.code(sql, language="sql")

        df = run_query(sql)
        st.subheader("Result")
        st.dataframe(df, use_container_width=True)

        if df.shape[1] == 2 and df.shape[0] > 1 and pd.api.types.is_numeric_dtype(df.iloc[:, 1]):
            st.bar_chart(df.set_index(df.columns[0]))

        if use_summary:
            with st.spinner("Summary ban rahi hai..."):
                summary = get_summary(question, df)
            st.subheader("Summary")
            st.write(summary)
    except Exception as e:
        st.error(f"Error: {e}")