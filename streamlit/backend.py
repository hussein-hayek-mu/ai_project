# Connects the Streamlit app to:
#   - the RAG pipeline       ../rag_full_all_steps/full_rag.py (the course RAG, step by step)
#   - the multi-agent graph  ../multi_agent/multi_agent.py
#
# A Python module is imported only once by the server, so the variables below
# stay in memory between clicks: the embedding model and ChromaDB load only once.
import os
import sys
import hmac

PROJECT_FOLDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PROJECT_FOLDER, "rag_full_all_steps"))
sys.path.insert(0, os.path.join(PROJECT_FOLDER, "multi_agent"))
import full_rag  # noqa: E402  (needs the lines above first; it also reads the .env file)

UPLOAD_FOLDER = os.path.join(full_rag.DOCUMENTS_FOLDER, "uploads")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD")

collection = None  # the ChromaDB collection, loaded the first time it is needed


# ---------- Staff login ----------
def check_password(password):
    """True if the password is the one in the .env file."""
    if not ADMIN_PASSWORD:
        return False
    return hmac.compare_digest(password.encode(), ADMIN_PASSWORD.encode())


# ---------- RAG ----------
def load_rag():
    global collection
    if collection is None:
        collection = full_rag.get_collection()
        full_rag.get_embedder()
    return collection


def add_uploaded_file(uploaded_file):
    """Save the file in documents/uploads/ and add its chunks to the vector database.
    Returns the number of chunks (0 = no text found, the file is not kept)."""
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    path = os.path.join(UPLOAD_FOLDER, uploaded_file.name)
    with open(path, "wb") as f:
        f.write(uploaded_file.getbuffer())
    try:
        count = full_rag.add_file(load_rag(), path)
    except Exception:
        count = 0  # e.g. a damaged or password-protected PDF
    if count == 0:
        os.remove(path)
    return count


def delete_uploaded_file(name):
    """Remove the file from the folder and from the vector database."""
    full_rag.remove_file(load_rag(), f"uploads/{name}")
    os.remove(os.path.join(UPLOAD_FOLDER, name))


def list_uploaded_files():
    if not os.path.isdir(UPLOAD_FOLDER):
        return []
    return sorted(os.listdir(UPLOAD_FOLDER))


def rebuild_index():
    """Delete and rebuild the whole vector database from the documents folder."""
    global collection
    collection = full_rag.get_collection(rebuild=True)
    return collection


def index_summary():
    """One row per chunk in the vector database."""
    data = load_rag().get(include=["metadatas", "documents"])
    return [{"chunk": chunk_id, "source": meta["source"], "folder": meta["folder"],
             "characters": len(text), "text": text}
            for chunk_id, meta, text in zip(data["ids"], data["metadatas"], data["documents"])]


# ---------- Multi-agent ----------
def load_agents():
    load_rag()  # the RAG agent needs the vector database
    import multi_agent  # imported once, then Python keeps it
    return multi_agent
