# Page "Home" (everyone): welcome, the 3 ways to use the app, the customer's orders
# and a few dishes to start with.
from datetime import datetime
import streamlit as st
from menu_data import MENU, RESTAURANT_NAME, PHONE, DELIVERY_FEES, money
from store import STORE
from customer import sign_in_form, dish_card, order_progress

# The 3 cards at the top: (title, text, page to open, link text)
HOW_IT_WORKS = [
    ("1. 🍽️ Browse", "Filter the menu by category, price and ingredients.",
     "app_pages/menu.py", "Open the menu"),
    ("2. 💬 Ask", "Ask the waiter about dishes, prices, delivery or payment.",
     "app_pages/rag_chat.py", "Ask the waiter"),
    ("3. ✅ Order", "Tell the AI agents what you want, even with a budget. They check it for you.",
     "app_pages/agents_chat.py", "Open the order assistant"),
]
# A few favourites shown at the bottom of the page
CHEF_PICKS = ["Cheese Burger", "Pizza Royale", "Shawarma Poulet", "Crêpe Nutella"]

customer = st.session_state.customer

# ---------- Welcome ----------
hour = datetime.now().hour
if hour < 12:
    greeting = "Good morning"
elif hour < 18:
    greeting = "Good afternoon"
else:
    greeting = "Good evening"
if customer:
    greeting += " " + customer["name"].split()[0]  # first name only

st.title(f"🏠 Welcome to {RESTAURANT_NAME}")
st.write(f"{greeting}! I'm your AI waiter. Browse the menu, ask me anything about the dishes "
         "and delivery, and order in a few clicks.")
st.markdown(f":green-badge[Open now · 24/7] :orange-badge[Angré, Abidjan] "
            f":blue-badge[{PHONE}] :violet-badge[Cash on delivery]")

# ---------- How it works ----------
for col, (title, text, page, link) in zip(st.columns(3), HOW_IT_WORKS):
    with col:
        with st.container(border=True, height="stretch"):
            st.subheader(title)
            st.write(text)
            st.page_link(page, label=link, icon="➡️")

# ---------- Quick facts about the menu ----------
col1, col2, col3 = st.columns(3)
col1.metric("🍽️ Dishes", len(MENU), border=True)
col2.metric("🛵 Delivery zones", len(DELIVERY_FEES), border=True)
col3.metric("💲 Starting from", f"{min([d.price for d in MENU]):,} F CFA", border=True)

# ---------- This customer's orders and their status ----------
st.subheader("🧾 My orders")
if customer is None:
    st.info("Sign in with your name and phone number to order and follow your orders.")
    col1, col2 = st.columns(2)
    with col1:
        sign_in_form("home")
else:
    # Orders are found by phone number, so they are still here after a refresh or on another device
    my_orders = [o for o in STORE["orders"] if o["phone"] == customer["phone"]]
    if not my_orders:
        st.info("You haven't placed an order yet.")
        st.page_link("app_pages/menu.py", label="Start ordering", icon="🍽️")
    for order in my_orders[::-1]:  # newest first
        with st.container(border=True):
            dishes = ", ".join([f"{item['qty']}× {item['name']}" for item in order["items"]])
            st.write(f"**Order #{order['id']}** ({order['time']}) — {dishes} — **{money(order['total'])}**")
            st.markdown(order_progress(order["status"]))
    if my_orders:
        st.button("🔄 Refresh my orders")

# ---------- Chef's picks ----------
st.subheader("⭐ Chef's picks")
columns = st.columns(len(CHEF_PICKS))
for col, dish in zip(columns, [dish for dish in MENU if dish.name in CHEF_PICKS]):
    with col:
        dish_card(dish, "home")
