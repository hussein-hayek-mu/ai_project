# RESTO24 AI Waiter - main file.  Run with:  streamlit run app.py
import streamlit as st
from menu_data import RESTAURANT_NAME, PHONE

st.set_page_config(page_title="RESTO24 AI Waiter", page_icon="🍽️", layout="wide")

# History of what was asked in this session (shown on the Home dashboard)
if "rag_history" not in st.session_state:
    st.session_state.rag_history = []      # questions asked on the RAG page
if "agent_history" not in st.session_state:
    st.session_state.agent_history = []    # messages sent to the agents

pages = [
    st.Page("app_pages/home.py", title="Home", icon="🏠", default=True),
    st.Page("app_pages/menu.py", title="Menu", icon="🍽️"),
    st.Page("app_pages/rag_page.py", title="RAG Assistant", icon="📚"),
    st.Page("app_pages/agents_page.py", title="Multi-Agent Assistant", icon="🤖"),
]
page = st.navigation(pages)

st.sidebar.title(f"🍽️ {RESTAURANT_NAME}")
st.sidebar.caption(f"AI waiter · Angré, Abidjan · open 24/7 · 📞 {PHONE}")

page.run()
