# RESTO24 AI Waiter - main file.  Run with:  streamlit run app.py
# It runs first on every rerun: setup, sidebar, login, navigation.
import streamlit as st
import backend
from menu_data import RESTAURANT_NAME, PHONE, ZONES, money
from customer import sign_in_form, sign_out, cart_total, cart_count

st.set_page_config(page_title="RESTO24 AI Waiter", page_icon="🍽️", layout="wide")

# ---------- Session state: private to each browser tab ----------
if "cart" not in st.session_state:
    st.session_state.cart = []             # dishes in this customer's order
if "customer" not in st.session_state:
    st.session_state.customer = None       # {"name", "phone"} once the customer signs in
if "rag_messages" not in st.session_state:
    st.session_state.rag_messages = []     # chat with the waiter (RAG)
if "agent_messages" not in st.session_state:
    st.session_state.agent_messages = []   # chat with the agents
if "is_staff" not in st.session_state:
    st.session_state.is_staff = False      # True after the staff password is entered

# ---------- Navigation: customers see 4 pages, staff see 4 more ----------
customer_pages = [
    st.Page("app_pages/home.py", title="Home", icon="🏠"),
    st.Page("app_pages/menu.py", title="Menu & Order", icon="🍽️"),
    st.Page("app_pages/rag_chat.py", title="Ask the Waiter", icon="💬"),
    st.Page("app_pages/agents_chat.py", title="Order Assistant", icon="🛎️"),
]
staff_pages = [
    st.Page("app_pages/dashboard.py", title="Dashboard", icon="📊"),
    st.Page("app_pages/kitchen.py", title="Kitchen Orders", icon="🧑‍🍳"),
    st.Page("app_pages/knowledge_base.py", title="Knowledge Base", icon="📚"),
    st.Page("app_pages/settings.py", title="AI Settings", icon="⚙️"),
]

# Staff see two menus at the top ("Customer" and "Staff") that open on click
if st.session_state.is_staff:
    page = st.navigation({"Customer": customer_pages, "Staff": staff_pages}, position="top")
else:
    page = st.navigation(customer_pages, position="top")

# ---------- Sidebar ----------
st.sidebar.title(f"🍽️ {RESTAURANT_NAME}")
st.sidebar.caption(f"Your AI waiter · 🟢 open 24/7 · 📞 {PHONE}")

# The customer signs in with a name and a phone number (see customer.py)
if st.session_state.customer:
    customer = st.session_state.customer
    st.sidebar.success(f"👤 {customer['name']} · {customer['phone']}")
    st.sidebar.button("Not you? Change", on_click=sign_out)
else:
    with st.sidebar.expander("👤 Sign in to order", expanded=True):
        sign_in_form("sidebar")

st.sidebar.selectbox("📍 Delivery zone", ZONES, key="zone")
st.sidebar.metric(f"🧾 My order · {cart_count()} item(s)", money(cart_total()))

st.sidebar.divider()
if st.session_state.is_staff:
    st.sidebar.success("Logged in as staff")
    if st.sidebar.button("🚪 Log out"):
        st.session_state.is_staff = False
        st.rerun()
else:
    with st.sidebar.expander("🔐 Staff login"):
        password = st.text_input("Password", type="password")
        if st.button("Log in"):
            if backend.check_password(password):
                st.session_state.is_staff = True
                st.rerun()
            else:
                st.error("Wrong password")

page.run()
