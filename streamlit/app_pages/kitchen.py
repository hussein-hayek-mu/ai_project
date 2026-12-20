import streamlit as st
from store import get_store
from menu_data import format_price

st.title("🧑‍🍳 Kitchen Orders")
st.caption("Staff only: orders sent by the customers. Move each order to the next step when it's ready.")

STATUSES = ["New", "Preparing", "Served"]
orders = get_store()["orders"]


def next_status(order):
    position = STATUSES.index(order["status"])
    order["status"] = STATUSES[position + 1]


# ---------- Filter ----------
show = st.multiselect("Show orders that are", STATUSES, default=["New", "Preparing"])
visible = [order for order in orders if order["status"] in show]

col1, col2, col3 = st.columns(3)
col1.metric("🆕 New", len([o for o in orders if o["status"] == "New"]), border=True)
col2.metric("🔥 Preparing", len([o for o in orders if o["status"] == "Preparing"]), border=True)
col3.metric("✅ Served", len([o for o in orders if o["status"] == "Served"]), border=True)

if st.button("🔄 Refresh"):
    st.rerun()

if not visible:
    st.info("No orders to show.")

# ---------- One card per order ----------
for order in visible:
    with st.container(border=True):
        info, action = st.columns([4, 1], vertical_alignment="center")
        with info:
            customer = order["customer"]
            st.markdown(f"**Order #{order['id']} — {customer['name']}** · {order['time']} · "
                        f"{format_price(order['total'])} (delivery {format_price(order['delivery_fee'])})")
            st.caption(f"📞 {customer['phone']} · 📍 {customer['zone']} — {customer['address']}")
            for item in order["items"]:
                st.write(f"- {item['qty']}× {item['name']}")
            if order["notes"]:
                st.caption(f"📝 {order['notes']}")
        with action:
            st.write(f"**{order['status']}**")
            if order["status"] != "Served":
                st.button("Next step ➡️", key=f"next_{order['id']}", on_click=next_status, args=(order,))
