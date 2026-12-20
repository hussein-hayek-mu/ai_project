# AI Waiter - main file.  Run with:  streamlit run app.py

import streamlit as st
from menu_data import RESTAURANT_NAME, PHONE_PREFIX, format_price
from rag_bridge import start_preloading

st.set_page_config(page_title="RESTO24 – AI Waiter", page_icon="🍽️", layout="wide")
start_preloading()  # loads the AI waiter in the background (once per server)

# ---------- Session state: private to each browser tab ----------
if "order" not in st.session_state:
    st.session_state.order = []        # dishes in this customer's cart
if "messages" not in st.session_state:
    st.session_state.messages = []     # this customer's chat history
if "is_staff" not in st.session_state:
    st.session_state.is_staff = False  # True after the staff PIN is entered
if "my_order_ids" not in st.session_state:
    st.session_state.my_order_ids = []  # orders placed from this browser tab (shown on Home)
if "customer_phone" not in st.session_state:
    st.session_state.customer_phone = PHONE_PREFIX + " "  # the phone field starts with +225

# Streamlit forgets a widget's value when you go to a page where the widget is not shown.
# Re-assigning these keys on every page keeps the customer's details while they browse.
for key in ["customer_name", "customer_phone", "customer_zone", "customer_address", "notes"]:
    if key in st.session_state:
        st.session_state[key] = st.session_state[key]

# ---------- Navigation: customers see 3 pages, staff see more ----------
customer_pages = [
    st.Page("app_pages/home.py", title="Home", icon="🏠"),
    st.Page("app_pages/menu.py", title="Menu & Order", icon="🍽️"),
    st.Page("app_pages/waiter.py", title="Ask the Waiter", icon="💬"),
]
staff_pages = [
    st.Page("app_pages/dashboard.py", title="Dashboard", icon="📊"),
    st.Page("app_pages/kitchen.py", title="Kitchen Orders", icon="🧑‍🍳"),
    st.Page("app_pages/knowledge_base.py", title="Knowledge Base", icon="📚"),
    st.Page("app_pages/settings.py", title="AI Settings", icon="⚙️"),
]

if st.session_state.is_staff:
    page = st.navigation({"Customer": customer_pages, "Staff": staff_pages}, position="top")
else:
    page = st.navigation(customer_pages, position="top")

# ---------- Sidebar ----------
st.sidebar.title(f"🍽️ {RESTAURANT_NAME}")
st.sidebar.caption("Your AI waiter · Angré, Abidjan · open 24/7")


total = sum([item["price"] * item["qty"] for item in st.session_state.order])
st.sidebar.metric("🧾 My order", format_price(total))

st.sidebar.divider()
if st.session_state.is_staff:
    st.sidebar.success("Logged in as staff")
    if st.sidebar.button("🚪 Log out"):
        st.session_state.is_staff = False
        st.rerun()
else:
    with st.sidebar.expander("🔐 Staff login"):
        pin = st.text_input("PIN", type="password")
        if st.button("Log in"):
            if pin == st.secrets["staff_pin"]:
                st.session_state.is_staff = True
                st.rerun()
            else:
                st.error("Wrong PIN")

page.run()
