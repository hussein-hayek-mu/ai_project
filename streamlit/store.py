# Shared data for ALL users (every customer and every staff member).
#
# st.session_state is private to one browser tab, so an order placed on a
# customer's phone would never reach the kitchen screen. @st.cache_resource
# creates this dictionary ONCE on the server and gives the same one to everybody.

import streamlit as st
from rag_bridge import full_rag


@st.cache_resource
def get_store():
    return {
        "orders": [],      # placed orders (the kitchen sees these)
        "questions": [],   # questions customers asked the waiter
        # The AI settings start with the values tested in rag/full_rag.py
        "settings": {
            "model": full_rag.DEEPSEEK_MODEL,
            "temperature": full_rag.TEMPERATURE,
            "top_k": full_rag.TOP_K,
        },
    }
