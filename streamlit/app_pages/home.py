import streamlit as st
import pandas as pd
from menu_data import MENU, CATEGORIES, RESTAURANT_NAME
from backend import full_rag

st.title(f"🏠 {RESTAURANT_NAME} – AI Waiter")
st.write("A generative AI assistant for RESTO24, a restaurant in Abidjan. "
         "It answers questions from the restaurant's own documents (RAG) and uses a team of "
         "AI agents to handle customer orders.")

# ---------- The 3 parts of the app ----------
col1, col2, col3 = st.columns(3)
with col1:
    with st.container(border=True):
        st.subheader("🍽️ Menu")
        st.write("Browse the dishes, filter by category and price.")
        st.page_link("app_pages/menu.py", label="Open the menu", icon="➡️")
with col2:
    with st.container(border=True):
        st.subheader("📚 RAG Assistant")
        st.write("See the full RAG pipeline: documents → chunks → vectors → search → answer.")
        st.page_link("app_pages/rag_page.py", label="Open the RAG page", icon="➡️")
with col3:
    with st.container(border=True):
        st.subheader("🤖 Multi-Agent")
        st.write("See the agents work together on one shared state to answer or plan an order.")
        st.page_link("app_pages/agents_page.py", label="Open the agents page", icon="➡️")

# ---------- Key numbers ----------
col1, col2, col3, col4 = st.columns(4)
col1.metric("🍽️ Dishes", len(MENU), border=True)
col2.metric("📄 Documents in the knowledge base", len(full_rag.list_document_files()), border=True)
col3.metric("💬 RAG questions (this session)", len(st.session_state.rag_history), border=True)
col4.metric("🤖 Agent runs (this session)", len(st.session_state.agent_history), border=True)

# ---------- Charts about the menu ----------
menu_df = pd.DataFrame([dish.to_dict() for dish in MENU])

left, right = st.columns(2)
with left:
    with st.container(border=True):
        st.subheader("Dishes per category")
        st.bar_chart(menu_df["Category"].value_counts(), horizontal=True)
with right:
    with st.container(border=True):
        st.subheader("Average price per category (F CFA)")
        st.bar_chart(menu_df.groupby("Category")["Price (F CFA)"].mean().round(), horizontal=True)

# ---------- What the agents did ----------
if st.session_state.agent_history:
    with st.container(border=True):
        st.subheader("Which path the agents took")
        routes = [run["route"] for run in st.session_state.agent_history]
        st.bar_chart(pd.Series(routes).value_counts())

with st.expander("📝 Everything asked in this session"):
    rows = [{"page": "RAG", "message": q} for q in st.session_state.rag_history]
    rows += [{"page": "Agents", "message": run["query"]} for run in st.session_state.agent_history]
    if rows:
        st.dataframe(pd.DataFrame(rows), hide_index=True)
    else:
        st.write("Nothing yet. Try the RAG or the Multi-Agent page.")

st.caption(f"Categories: {', '.join(CATEGORIES)}")
