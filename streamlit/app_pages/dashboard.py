import streamlit as st
import pandas as pd
from menu_data import MENU, money
from backend import full_rag
from store import STORE

st.title("📊 Dashboard")
st.caption("Staff only: how the restaurant and the AI waiter are doing.")

orders = STORE["orders"]
questions = STORE["questions"]

# ---------- Key numbers ----------
revenue = sum([order["total"] for order in orders])
customers = {order["phone"]: order["customer"] for order in orders}  # one entry per phone number
col1, col2, col3, col4, col5 = st.columns(5)
col1.metric("🧾 Orders", len(orders), border=True)
col2.metric("👥 Customers", len(customers), border=True)
col3.metric("💰 Revenue", f"{revenue:,} F CFA", border=True)
col4.metric("💬 Messages to the AI", len(questions), border=True)
col5.metric("📚 Documents", len(full_rag.list_document_files()), border=True)

# ---------- Orders ----------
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

# ---------- Customers ----------
with st.container(border=True):
    st.subheader("👥 Best customers")
    if orders:
        table = pd.DataFrame([{"customer": o["customer"], "phone": o["phone"], "total": o["total"]}
                              for o in orders])
        best = table.groupby(["customer", "phone"])["total"].agg(["count", "sum"]).reset_index()
        best.columns = ["Customer", "Phone", "Orders", "Spent (F CFA)"]
        st.dataframe(best.sort_values("Spent (F CFA)", ascending=False), hide_index=True)
        st.caption(f"Total revenue: {money(revenue)}")
    else:
        st.info("No orders yet.")

# ---------- The AI ----------
left, right = st.columns(2)
with left:
    with st.container(border=True):
        st.subheader("💬 Messages per chat")
        if questions:
            st.bar_chart(pd.DataFrame(questions)["chat"].value_counts())
        else:
            st.info("No messages yet.")
with right:
    with st.container(border=True):
        st.subheader("🤖 Paths taken by the agents")
        paths = [q["agents path"] for q in questions if q["agents path"]]
        if paths:
            st.bar_chart(pd.Series(paths).value_counts())
        else:
            st.info("Nobody used the order assistant yet.")

# ---------- The menu ----------
menu_df = pd.DataFrame([dish.to_dict() for dish in MENU])
left, right = st.columns(2)
with left:
    with st.container(border=True):
        st.subheader("🍽️ Dishes per category")
        st.bar_chart(menu_df["Category"].value_counts())
with right:
    with st.container(border=True):
        st.subheader("💲 Average price per category (F CFA)")
        st.bar_chart(menu_df.groupby("Category")["Price (F CFA)"].mean().round())

# ---------- What customers ask ----------
with st.expander(f"💬 Latest messages from customers ({len(questions)})"):
    if questions:
        st.dataframe(pd.DataFrame(questions[::-1]), hide_index=True)
    else:
        st.write("No messages yet.")
