# Page "Dashboard" (staff only): key numbers and charts about the orders,
# the customers, the AI chats and the menu.
import streamlit as st
import pandas as pd
from menu_data import MENU, money
from backend import full_rag
from store import STORE

orders = STORE["orders"]
questions = STORE["questions"]


def chart_card(title, data, empty_text):
    """A bordered card with a bar chart, or a message when there is no data yet."""
    with st.container(border=True):
        st.subheader(title)
        if len(data) > 0:
            st.bar_chart(data)
        else:
            st.info(empty_text)


# ---------- Prepare the data ----------
revenue = sum([order["total"] for order in orders])
customers = {order["phone"]: order["customer"] for order in orders}  # one entry per phone number
ordered_items = [item for order in orders for item in order["items"]]
agent_paths = [q["agents path"] for q in questions if q["agents path"]]
menu_df = pd.DataFrame([dish.to_dict() for dish in MENU])

# How many of each value, e.g. {"New": 3, "Delivered": 5}, ready for a bar chart
most_ordered = pd.DataFrame(ordered_items, columns=["name", "qty"]).groupby("name")["qty"].sum()
orders_by_status = pd.Series([order["status"] for order in orders], name="status").value_counts()
messages_by_chat = pd.Series([q["chat"] for q in questions], name="chat").value_counts()
paths_count = pd.Series(agent_paths).value_counts()

# ---------- Page ----------
st.title("📊 Dashboard")
st.caption("Staff only: how the restaurant and the AI waiter are doing.")

col1, col2, col3, col4, col5 = st.columns(5)
col1.metric("🧾 Orders", len(orders), border=True)
col2.metric("👥 Customers", len(customers), border=True)
col3.metric("💰 Revenue", f"{revenue:,} F CFA", border=True)
col4.metric("💬 Messages to the AI", len(questions), border=True)
col5.metric("📚 Documents", len(full_rag.list_document_files()), border=True)

# ---------- Orders ----------
left, right = st.columns(2)
with left:
    chart_card("🔥 Most ordered dishes", most_ordered, "No orders yet.")
with right:
    chart_card("📦 Orders by status", orders_by_status, "No orders yet.")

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
    chart_card("💬 Messages per chat", messages_by_chat, "No messages yet.")
with right:
    chart_card("🤖 Paths taken by the agents", paths_count, "Nobody used the order assistant yet.")

# ---------- The menu ----------
left, right = st.columns(2)
with left:
    chart_card("🍽️ Dishes per category", menu_df["Category"].value_counts(), "")
with right:
    chart_card("💲 Average price per category (F CFA)",
               menu_df.groupby("Category")["Price (F CFA)"].mean().round(), "")

# ---------- What customers ask ----------
with st.expander(f"💬 Latest messages from customers ({len(questions)})"):
    if questions:
        st.dataframe(pd.DataFrame(questions[::-1]), hide_index=True)
    else:
        st.write("No messages yet.")
