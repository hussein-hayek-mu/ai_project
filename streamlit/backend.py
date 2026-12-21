# Connects the Streamlit app to:
#   - the RAG pipeline       ../rag/full_rag.py
#   - the multi-agent graph  ../multi_agent/multi_agent.py
import os
import sys
import streamlit as st

PROJECT_FOLDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PROJECT_FOLDER, "rag"))
sys.path.insert(0, os.path.join(PROJECT_FOLDER, "multi_agent"))
import full_rag  # noqa: E402  (needs the lines above first)

UPLOAD_FOLDER = os.path.join(full_rag.DOCUMENTS_FOLDER, "uploads")


# ---------- RAG ----------
@st.cache_resource(show_spinner="Loading the embedding model and the vector database...")
def load_rag():
    """Loaded once for the whole server, not at every click."""
    collection = full_rag.get_collection()
    full_rag.get_embedder()
    return collection


def rebuild_index():
    """Delete and rebuild the vector database (after uploading new documents)."""
    load_rag.clear()
    full_rag.get_collection(rebuild=True)
    return load_rag()


def save_uploaded_file(uploaded_file):
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    with open(os.path.join(UPLOAD_FOLDER, uploaded_file.name), "wb") as f:
        f.write(uploaded_file.getbuffer())
    return uploaded_file.name


def index_summary():
    """One row per chunk in the vector database."""
    data = load_rag().get(include=["metadatas", "documents"])
    return [{"chunk": chunk_id, "source": meta["source"], "folder": meta["folder"],
             "characters": len(text), "text": text}
            for chunk_id, meta, text in zip(data["ids"], data["metadatas"], data["documents"])]


# ---------- Multi-agent ----------
@st.cache_resource(show_spinner="Building the agents graph...")
def load_agents():
    load_rag()  # the RAG agent needs the vector database
    import multi_agent
    return multi_agent
