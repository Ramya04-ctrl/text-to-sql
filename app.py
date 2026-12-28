import os
import time

import pandas as pd
import plotly.express as px
import streamlit as st

if not os.path.exists("shop.db"):
    import make_db  # noqa: F401  (creates the database on first run)

from agent import ask, explain
from database import UnsafeQuery, run_query

INDIGO, MARIGOLD = "#28347A", "#E8A317"
COLOURS = [INDIGO, MARIGOLD, "#B8336A", "#1F8A70", "#6C7FD8", "#8C5A3C"]
EXAMPLES = [
    "Show total revenue for each category",
    "What are the top 5 customers by total spending?",
    "Show revenue for each month",
    "Which products have stock below 30?",
    "Show the number of orders for each payment method",
]

st.set_page_config(page_title="Ask Your Shop", page_icon="🧵", layout="wide")
st.markdown(f"""<style>
.banner {{background:{INDIGO}; color:white; padding:1.6rem 2rem; border-radius:6px;
  border-bottom:10px solid {MARIGOLD}; margin-bottom:1rem;}}
.banner h1 {{color:white; margin:0; padding:0;}}
.banner p {{margin:.4rem 0 0;}}
</style>
<div class="banner"><h1>Ask Your Shop</h1>
<p>Type a question in English. Get the answer, the chart and the SQL.</p></div>""",
            unsafe_allow_html=True)

st.session_state.setdefault("history", [])
st.session_state.setdefault("current", None)
st.session_state.setdefault("question", "")


def use_example(text):
    st.session_state.question = text


def show_chart(data, key):
    numbers = [c for c in data.select_dtypes("number").columns if not c.lower().endswith("_id")]
    labels = [c for c in data.columns if c not in data.select_dtypes("number").columns]
    if len(data) < 2 or not numbers or not labels:
        st.info("A chart needs at least 2 rows, one name column and one number column.")
        return
    a, b, c = st.columns(3)
    kind = a.selectbox("Chart type", ["Bar", "Line", "Pie"], key=f"kind{key}")
    x = b.selectbox("Labels", labels, key=f"x{key}")
    y = c.selectbox("Values", numbers, key=f"y{key}")
    if kind == "Pie":
        fig = px.pie(data, names=x, values=y, color_discrete_sequence=COLOURS, hole=0.45)
    else:
        draw = px.bar if kind == "Bar" else px.line
        fig = draw(data, x=x, y=y, color_discrete_sequence=COLOURS)
    st.plotly_chart(fig, key=f"fig{key}")


with st.sidebar:
    st.header("Try a question")
    for i, text in enumerate(EXAMPLES):
        st.button(text, key=f"ex{i}", on_click=use_example, args=(text,), width="stretch")
    st.header("Tables")
    for table in ["customers", "products", "orders", "order_items"]:
        with st.expander(table):
            st.write(", ".join(run_query(f"SELECT * FROM {table} LIMIT 1").columns))

ask_tab, dash_tab, data_tab, sql_tab, history_tab, test_tab = st.tabs(
    ["Ask", "Dashboard", "Browse data", "SQL playground", "History", "Test score"])

with ask_tab:
    question = st.text_input("Your question", key="question")
    if st.button("Get answer", type="primary") and question.strip():
        start = time.time()
        try:
            with st.spinner("Writing and running the SQL..."):
                result = ask(question)
        except Exception as e:
            st.error(f"Could not reach the model. Check your Groq key. Details: {e}")
        else:
            result.update(question=question, seconds=round(time.time() - start, 1),
                          explanation="")
            st.session_state.current = result
            st.session_state.history.append(result)

    result = st.session_state.current
    if result:
        st.subheader(result["question"])
        m1, m2, m3 = st.columns(3)
        m1.metric("Time taken", f"{result['seconds']} s")
        m2.metric("Tries", result["tries"])
        m3.metric("Rows", 0 if result["data"] is None else len(result["data"]))
        if result["error"]:
            st.error(result["error"])
        elif result["data"].empty:
            st.info("No matching rows. Try a different question.")
        else:
            data = result["data"]
            st.dataframe(data, hide_index=True)
            st.download_button("Download CSV", data.to_csv(index=False), "answer.csv")
            show_chart(data, "ask")
        if result["sql"]:
            st.code(result["sql"], language="sql")
            if not result["error"] and st.button("Explain this SQL"):
                try:
                    result["explanation"] = explain(result["question"], result["sql"])
                except Exception as e:
                    st.error(f"Could not get an explanation: {e}")
            if result["explanation"]:
                st.markdown(result["explanation"])

with dash_tab:
    totals = run_query("""SELECT SUM(quantity*unit_price) AS revenue,
        COUNT(DISTINCT order_id) AS orders, SUM(quantity) AS items FROM order_items""").iloc[0]
    a, b, c = st.columns(3)
    a.metric("Total revenue", f"₹{totals['revenue']:,.0f}")
    b.metric("Orders", f"{totals['orders']:.0f}")
    c.metric("Items sold", f"{totals['items']:.0f}")
    join = " FROM order_items oi JOIN orders o USING(order_id) JOIN products p USING(product_id) "
    monthly = run_query("SELECT substr(o.order_date,1,7) AS month, "
                        "SUM(oi.quantity*oi.unit_price) AS revenue" + join + "GROUP BY 1 ORDER BY 1")
    category = run_query("SELECT p.category, SUM(oi.quantity*oi.unit_price) AS revenue"
                         + join + "GROUP BY 1")
    left, right = st.columns([3, 2])
    left.plotly_chart(px.line(monthly, x="month", y="revenue", markers=True,
                              title="Revenue by month", color_discrete_sequence=COLOURS))
    right.plotly_chart(px.pie(category, names="category", values="revenue", hole=0.45,
                              title="Revenue by category", color_discrete_sequence=COLOURS))
    st.subheader("Low stock (below 30)")
    st.dataframe(run_query("SELECT name, stock FROM products WHERE stock < 30 ORDER BY stock"),
                 hide_index=True)

with data_tab:
    table = st.selectbox("Table", ["customers", "products", "orders", "order_items"])
    rows = run_query(f"SELECT * FROM {table}")
    search = st.text_input("Search in this table")
    if search:
        match = rows.astype(str).apply(lambda col: col.str.contains(search, case=False, regex=False))
        rows = rows[match.any(axis=1)]
    st.dataframe(rows, hide_index=True)
    st.caption(f"{len(rows)} rows")

with sql_tab:
    st.write("Practise SQL here. Only SELECT queries work.")
    my_sql = st.text_area("Your SQL", "SELECT name, price FROM products ORDER BY price DESC")
    if st.button("Run SQL"):
        try:
            st.dataframe(run_query(my_sql), hide_index=True)
        except (UnsafeQuery, Exception) as e:
            st.error(str(e))

with history_tab:
    if not st.session_state.history:
        st.info("Ask a question and it will show here.")
    for item in reversed(st.session_state.history):
        with st.expander(item["question"]):
            st.code(item["sql"], language="sql")
            if item["error"]:
                st.error(item["error"])
            else:
                st.dataframe(item["data"], hide_index=True)
    if st.session_state.history and st.button("Clear history"):
        st.session_state.history, st.session_state.current = [], None
        st.rerun()

with test_tab:
    if os.path.exists("report.csv"):
        report = pd.read_csv("report.csv")
        tested = report[report["status"] != "api_error"]
        if len(tested):
            passed = (tested["status"] == "pass").sum()
            st.metric("Correct answers", f"{passed} out of {len(tested)}")
        st.dataframe(report, hide_index=True)
    else:
        st.info("Run python evaluate.py to see your score here.")
