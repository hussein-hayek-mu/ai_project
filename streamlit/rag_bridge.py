# The ONLY file of the Streamlit app that talks to the RAG pipeline (rag/full_rag.py).
#
# - It makes the folder ../rag importable, so "import full_rag" works.
# - It loads the heavy parts (embedding model, ChromaDB, keyword index) ONCE for the
#   whole server with @st.cache_resource, instead of at every click.
# - It turns the RAG result into the reply format the pages already use:
#   {"answer": ..., "sources": [...], "steps": [...]}

import os
import sys
import shutil
import threading
import streamlit as st

PROJECT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
RAG_DIR = os.path.join(PROJECT_DIR, "rag")
if RAG_DIR not in sys.path:
    sys.path.insert(0, RAG_DIR)

import full_rag  # noqa: E402  (must come after the sys.path line above)

UPLOAD_FOLDER = os.path.join(full_rag.DOCUMENTS_FOLDER, "uploads")


_load_lock = threading.Lock()  # so the background preload and a page never load twice at once


def _load_everything():
    """Open (and if needed build) the vector database, and load the models."""
    with _load_lock:
        collection = full_rag.get_db_collection()  # rebuilds by itself if the documents changed
        full_rag.get_embedder()                     # ~6 s the first time (1 GB model)
        full_rag.get_keyword_index(collection)
        return collection


@st.cache_resource(show_spinner="Loading the AI waiter (the first start can take a minute)...")
def load_rag():
    """The AI waiter, loaded once for the whole server (fast if the preload already ran)."""
    return _load_everything()


@st.cache_resource
def start_preloading():
    """
    Called by app.py on the first visit: loads the AI in a BACKGROUND thread, so pages
    appear immediately and the waiter is usually ready before the customer opens it.
    @st.cache_resource makes sure the thread is started only once per server.
    """
    threading.Thread(target=_load_everything, daemon=True).start()
    return True


def refresh_index():
    """After adding/removing files: reload. full_rag sees the documents changed and re-indexes."""
    load_rag.clear()
    return load_rag()


def rebuild_index():
    """Force a full re-index (used by the Knowledge Base page)."""
    load_rag.clear()
    full_rag.get_db_collection(rebuild=True)
    return load_rag()


def to_rag_history(messages):
    """The chat page stores the waiter's replies as dicts; the RAG wants plain text."""
    history = []
    for m in messages:
        content = m["content"] if m["role"] == "user" else m["content"]["answer"]
        history.append({"role": m["role"], "content": content})
    return history


def get_waiter_reply(question, messages, settings):
    """
    One full RAG turn: rewrite the follow-up -> hybrid search -> prompt -> DeepSeek.
    messages = the chat history BEFORE this question (st.session_state.messages).
    """
    collection = load_rag()
    result = full_rag.answer_question(
        question,
        to_rag_history(messages),
        collection,
        top_k=settings["top_k"],
        temperature=settings["temperature"],
    )

    sources = [
        {
            "document": c["metadata"].get("source", c["id"]),
            "id": c["id"],
            "type": c["metadata"].get("type", ""),
            "text": c["text"],
        }
        for c in result["chunks"]
    ]

    # A readable trace of what the RAG did, shown under each answer.
    search_query = result["search_query"]
    steps = []
    if search_query != question:
        steps.append(("✏️ Follow-up rewritten for the search", search_query))
    steps.append(("🔎 Hybrid search (vectors + keywords)",
                  f"{len(sources)} document chunks retrieved from the knowledge base"))
    limit = full_rag.detect_price_limit(search_query)
    if limit:
        steps.append(("💰 Budget filter", f"menu items with a price up to {limit:,} F CFA"))
    if full_rag.is_comparison_question(search_query):
        steps.append(("⚖️ Price comparison", "section tables and the price list were added"))
    steps.append(("🧑‍🍳 Answer written by the LLM",
                  f"{full_rag.DEEPSEEK_MODEL} · temperature {settings['temperature']}"))

    return {"answer": result["answer"], "sources": sources, "steps": steps}


def search_documents(query, top_k):
    """Search only (no LLM): used by 'Test the search' on the Knowledge Base page."""
    return full_rag.retrieve_relevant_chunks(query, load_rag(), top_k=top_k)


def knowledge_base_summary():
    """One row per document in the index: source, type and number of chunks."""
    data = load_rag().get(include=["metadatas"])
    docs = {}
    for meta in data["metadatas"]:
        source = meta.get("source", "?")
        row = docs.setdefault(source, {"document": source,
                                       "folder": meta.get("folder", ""),
                                       "type": meta.get("type", ""),
                                       "chunks": 0})
        row["chunks"] += 1
    return sorted(docs.values(), key=lambda r: r["document"]), len(data["metadatas"])


def save_uploaded_file(uploaded_file):
    """Save an uploaded file in documents/uploads/. The next load_rag() re-indexes."""
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    name = os.path.basename(uploaded_file.name)
    with open(os.path.join(UPLOAD_FOLDER, name), "wb") as f:
        f.write(uploaded_file.getbuffer())
    return name


def list_uploaded_files():
    if not os.path.isdir(UPLOAD_FOLDER):
        return []
    return sorted(os.listdir(UPLOAD_FOLDER))


def remove_uploaded_files():
    """Delete ONLY the files uploaded from the app (never the restaurant's documents)."""
    if os.path.isdir(UPLOAD_FOLDER):
        shutil.rmtree(UPLOAD_FOLDER)
