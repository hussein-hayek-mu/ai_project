import streamlit as st
from store import get_store
from rag_bridge import full_rag

st.title("⚙️ AI Settings")
st.caption("Staff only: these settings apply to the AI waiter for every table.")

settings = get_store()["settings"]

with st.form("settings_form"):
    st.text_input("LLM model (set in the .env file)", settings["model"] or "No model in .env", disabled=True)
    temperature = st.slider("Creativity (temperature)", 0.0, 1.0, float(settings["temperature"]), step=0.1,
                            help="Low = precise answers, high = more creative answers. "
                                 f"Recommended for a waiter: {full_rag.TEMPERATURE}.")
    top_k = st.slider("Sources to retrieve (top-k)", 1, 10, int(settings["top_k"]),
                      help="How many document chunks the RAG search sends to the AI. "
                           f"Recommended: {full_rag.TOP_K}.")
    col1, col2 = st.columns(2)
    saved = col1.form_submit_button("💾 Save settings", type="primary")
    reset = col2.form_submit_button("↩️ Back to recommended values")

if saved:
    settings["temperature"] = temperature
    settings["top_k"] = top_k
    st.success("Settings saved. The next answers will use them.")
if reset:
    settings["temperature"] = full_rag.TEMPERATURE
    settings["top_k"] = full_rag.TOP_K
    st.rerun()

if not full_rag.DEEPSEEK_API_KEY:
    st.error("No DEEPSEEK_API_KEY found in the .env file: the waiter cannot answer.")

st.subheader("Current settings")
st.json(settings)

with st.expander("Fixed RAG settings (in rag/full_rag.py)"):
    st.json({
        "embedding_model": full_rag.EMBEDDING_MODEL,
        "max_chunk_chars": full_rag.MAX_CHUNK_CHARS,
        "max_answer_tokens": full_rag.MAX_TOKENS,
        "conversation_memory_messages": full_rag.MAX_HISTORY_MESSAGES,
        "search": "hybrid (vectors + BM25 keywords, Reciprocal Rank Fusion)",
    })
