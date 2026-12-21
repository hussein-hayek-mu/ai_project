# Page "Kitchen Orders" (staff only): every order, newest first.
# The staff move each order to the next step: New -> Preparing -> Delivered.
import streamlit as st
from menu_data import money
from store import STORE, set_status
from customer import STATUSES, STATUS_EMOJI, order_progress

# The button shown for each status (a delivered order has no next step)
NEXT_ACTION = {"New": "👨‍🍳 Start preparing", "Preparing": "🛵 Mark as delivered"}

orders = STORE["orders"]


def next_status(order):
    position = STATUSES.index(order["status"])
    set_status(order, STATUSES[position + 1])  # also saved in data.json


def show_order(order):
    """One order: who, what and where on the left, the total and the next step on the right."""
    info, action = st.columns(2, vertical_alignment="center")
    with info:
        st.markdown(f"### Order #{order['id']} · {order['customer']}")
        st.caption(f"📞 {order['phone']} · 🕒 {order['time']} · 📍 {order['zone']} · via {order['source']}")
        for item in order["items"]:
            st.write(f"- **{item['qty']}×** {item['name']}")
        if order["notes"]:
            st.warning(f"📝 {order['notes']}")
        st.markdown(order_progress(order["status"]))
    with action:
        st.metric("To collect (cash)", f"{order['total']:,} F")
        st.caption(money(order["total"]))
        if order["status"] in NEXT_ACTION:
            st.button(NEXT_ACTION[order["status"]], key=f"next_{order['id']}", on_click=next_status, args=(order,))


# ---------- Page ----------
st.title("🧑‍🍳 Kitchen Orders")
st.caption("Staff only: orders from the menu and from the order assistant, newest first. "
           "Move each order to the next step when it's ready.")

# How many orders are at each step
for col, status in zip(st.columns(3), STATUSES):
    count = len([order for order in orders if order["status"] == status])
    col.metric(f"{STATUS_EMOJI[status]} {status}", count, border=True)

# ---------- Filter ----------
col1, col2 = st.columns(2, vertical_alignment="bottom")
show = col1.multiselect("Show orders that are", STATUSES, default=["New", "Preparing"])
col2.button("🔄 Refresh")  # a click reruns the page, so new orders appear

visible = [order for order in orders if order["status"] in show]
if not visible:
    st.info("No orders to show. Time for a coffee ☕")

# ---------- One block per order, newest first ----------
for order in visible[::-1]:
    with st.container(border=True):
        show_order(order)
