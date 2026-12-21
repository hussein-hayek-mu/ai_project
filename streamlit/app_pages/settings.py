# Page "AI Settings" (staff only): the temperature and top-k used by the waiter chat (RAG).
# They are kept in STORE, so they apply to every customer.
import streamlit as st
from backend import full_rag
from store import STORE

settings = STORE["settings"]


def save_settings():
    settings["temperature"] = st.session_state.temperature
    settings["top_k"] = st.session_state.top_k
    st.session_state.settings_saved = True


# ---------- Page ----------
st.title("⚙️ AI Settings")
st.caption("Staff only: these settings apply to the waiter chat (RAG) for every customer.")

st.write(f"LLM model (set in the .env file): `{full_rag.DEEPSEEK_MODEL}`")
st.write(f"Dollar rate (set in the .env file): 1 $ = {full_rag.USD_RATE:,.0f} F CFA")

with st.form("settings_form"):
    st.slider("Creativity (temperature)", 0.0, 1.0, settings["temperature"], 0.1, key="temperature",
              help="Low = precise answers, high = more creative answers.")
    st.slider("Chunks to retrieve (top-k)", 1, 10, settings["top_k"], key="top_k",
              help="How many document chunks the RAG search sends to the AI.")
    st.form_submit_button("💾 Save settings", on_click=save_settings)

if st.session_state.settings_saved:
    st.success("Settings saved.")
    st.session_state.settings_saved = False

st.subheader("Current settings")
st.json(settings)
