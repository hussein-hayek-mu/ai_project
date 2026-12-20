import streamlit as st
from menu_data import MENU, CATEGORIES, RESTAURANT_NAME, PHONE, format_price
from store import get_store

st.title(f"🏠 Welcome to {RESTAURANT_NAME}")
st.write("I'm your AI waiter. Browse the menu, ask me anything about the dishes, prices or delivery, "
         "and order for delivery.")

# ---------- How it works ----------
col1, col2, col3 = st.columns(3)
with col1:
    with st.container(border=True):
        st.subheader("1. 🍽️ Browse")
        st.write("Browse the 4 menu categories, search a dish and filter by price.")
        st.page_link("app_pages/menu.py", label="Open the menu", icon="➡️")
with col2:
    with st.container(border=True):
        st.subheader("2. 💬 Ask")
        st.write("Ask the waiter about ingredients, prices, delivery or what to try.")
        st.page_link("app_pages/waiter.py", label="Ask the waiter", icon="➡️")
with col3:
    with st.container(border=True):
        st.subheader("3. ✅ Order")
        st.write("Add dishes to your order and send it to the kitchen.")
        st.page_link("app_pages/menu.py", label="Start ordering", icon="➡️")

# ---------- Quick facts about the menu ----------
col1, col2, col3 = st.columns(3)
col1.metric("🍽️ Dishes", len(MENU), border=True)
col2.metric("📂 Categories", len(CATEGORIES), border=True)
col3.metric("💲 Starting from", format_price(min([d["price"] for d in MENU])), border=True)
st.caption(f"📍 Angré 8e tranche, opposite the CNPS housing estate, Abidjan · 🕒 Open 24/7 · "
           f"📞 {PHONE} · 💵 Cash only")

# ---------- This customer's orders and their status ----------
st.subheader("🧾 Your orders")
my_orders = [o for o in get_store()["orders"] if o["id"] in st.session_state.my_order_ids]

if not my_orders:
    st.info("You haven't placed an order yet.")
for order in my_orders:
    dishes = ", ".join([f"{item['qty']}× {item['name']}" for item in order["items"]])
    st.write(f"**Order #{order['id']}** ({order['time']}) — {dishes} — **{order['status']}**")
