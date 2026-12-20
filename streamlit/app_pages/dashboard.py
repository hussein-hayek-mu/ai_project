import streamlit as st
import pandas as pd
from menu_data import MENU
from store import get_store
from menu_data import format_price
import rag_bridge

st.title("📊 Dashboard")
st.caption("Staff only: how the restaurant and the AI waiter are doing.")

store = get_store()
orders = store["orders"]
questions = store["questions"]

# ---------- Key numbers ----------
revenue = sum([order["total"] for order in orders])
col1, col2, col3, col4 = st.columns(4)
col1.metric("🧾 Orders", len(orders), border=True)
col2.metric("💰 Revenue", format_price(revenue), border=True)
col3.metric("💬 Questions asked", len(questions), border=True)
col4.metric("📚 Documents in the AI's knowledge", len(rag_bridge.full_rag.list_document_files(rag_bridge.full_rag.DOCUMENTS_FOLDER)), border=True)

# ---------- Charts ----------
left, right = st.columns(2)

with left:
    with st.container(border=True):
        st.subheader("🔥 Most ordered dishes")
        ordered_items = [item for order in orders for item in order["items"]]
        if ordered_items:
            st.bar_chart(pd.DataFrame(ordered_items).groupby("name")["qty"].sum())
        else:
            st.info("No orders yet.")

with right:
    with st.container(border=True):
        st.subheader("📦 Orders by status")
        if orders:
            st.bar_chart(pd.DataFrame(orders)["status"].value_counts())
        else:
            st.info("No orders yet.")

left, right = st.columns(2)

with left:
    with st.container(border=True):
        st.subheader("🍽️ Dishes per category")
        st.bar_chart(pd.DataFrame(MENU)["tab_en"].value_counts())

with right:
    with st.container(border=True):
        st.subheader("💲 Average price per category (F CFA)")
        st.bar_chart(pd.DataFrame(MENU).groupby("tab_en")["price"].mean().round())

# ---------- What customers ask ----------
with st.expander(f"💬 Latest questions from customers ({len(questions)})"):
    if questions:
        st.dataframe(pd.DataFrame(questions[::-1]), hide_index=True)
    else:
        st.write("No questions yet.")
