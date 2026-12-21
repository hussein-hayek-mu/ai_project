"""
RESTO24 AI waiter - RAG pipeline.

The customer asks in English, the restaurant documents are in French.

The 7 steps of the pipeline:
    1. Knowledge sources   -> load the documents from the documents/ folder
    2. Document processing -> split them into chunks
    3. Embeddings          -> turn every chunk into a vector
    4. Vector database     -> store the vectors in ChromaDB
    5. Semantic search     -> find the chunks closest to the question
    6. LLM                 -> send the question + the chunks to DeepSeek
    7. Grounded answer     -> the answer comes back with its sources

Run it in the terminal:
    python full_rag.py             # chat with the waiter
    python full_rag.py --rebuild   # rebuild the vector database first
"""
import os
import re
import sys
import json
from dotenv import load_dotenv

# Print French characters correctly in the Windows terminal
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

# ---------- Settings ----------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(BASE_DIR)
DOCUMENTS_FOLDER = os.path.join(PROJECT_DIR, "documents")
CHROMA_FOLDER = os.path.join(BASE_DIR, "chroma_persist")
SYSTEM_PROMPT_FILE = os.path.join(BASE_DIR, "system_prompt_en.md")
COLLECTION_NAME = "resto24"

# Multilingual model: English questions, French documents.
# The e5 models want "query: " before a question and "passage: " before a document.
EMBEDDING_MODEL = "intfloat/multilingual-e5-base"

MAX_CHUNK_CHARS = 2500   # a document smaller than this stays in one chunk
CHUNK_OVERLAP = 200      # overlap between two chunks when we cut by size
TOP_K = 6                # how many chunks we send to the LLM
TEMPERATURE = 0.2
MAX_TOKENS = 1000

load_dotenv(os.path.join(PROJECT_DIR, ".env"))
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")
DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")

# About 600 F CFA for 1 US dollar (the rate moves a little: change USD_RATE in .env)
USD_RATE = float(os.getenv("USD_RATE", 600))

SUPPORTED_FILES = [".md", ".txt", ".pdf"]


# ==========================================================
# STEP 1: Knowledge sources (load the documents)
# ==========================================================
def parse_front_matter(raw):
    """
    Our .md files start with a header between two '---' lines:
        ---
        type: "menu_item"
        price_min: 4500
        ---
    Returns (metadata dict, text without the header).
    """
    match = re.match(r"^---\s*\n(.*?)\n---\s*\n(.*)$", raw.lstrip("\ufeff"), re.S)
    if not match:
        return {}, raw

    header, body = match.groups()
    metadata = {}
    for line in header.splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        try:
            metadata[key.strip()] = json.loads(value.strip())
        except json.JSONDecodeError:
            metadata[key.strip()] = value.strip().strip('"')
    return metadata, body.strip()


def read_file(path):
    if path.endswith(".pdf"):
        from PyPDF2 import PdfReader
        return "\n".join(page.extract_text() or "" for page in PdfReader(path).pages)
    with open(path, encoding="utf-8", errors="replace") as f:  # a wrong character never stops the upload
        return f.read()


def list_document_files(folder=DOCUMENTS_FOLDER):
    """Every supported file in the folder and its subfolders."""
    paths = []
    for root, dirs, files in os.walk(folder):
        dirs.sort()
        for name in sorted(files):
            if os.path.splitext(name)[1].lower() in SUPPORTED_FILES:
                paths.append(os.path.join(root, name))
    return paths


def load_file(path, folder=DOCUMENTS_FOLDER):
    """One document: {"id", "source", "text", "metadata"}. None if the file is empty."""
    source = os.path.relpath(path, folder).replace("\\", "/")  # e.g. items/burger-snacks/cheese-burger.md
    metadata, text = parse_front_matter(read_file(path))
    if not text.strip():
        return None
    return {"id": os.path.splitext(source)[0], "source": source,
            "text": text.strip(), "metadata": metadata}


def load_documents(folder=DOCUMENTS_FOLDER):
    """Returns the list of all the documents in the folder."""
    documents = [load_file(path, folder) for path in list_document_files(folder)]
    documents = [doc for doc in documents if doc]
    print(f"Step 1: loaded {len(documents)} documents")
    return documents


# ==========================================================
# STEP 2: Document processing (split into chunks)
# ==========================================================
def split_by_size(text, size=MAX_CHUNK_CHARS, overlap=CHUNK_OVERLAP):
    """Cut a long text in pieces of `size` characters that overlap a little."""
    pieces = []
    start = 0
    while start < len(text):
        pieces.append(text[start:start + size])
        start += size - overlap
    return pieces


def split_document(text, doc_type):
    """
    Most of our documents are small (one dish, one zone...), so one document = one chunk.
    - The FAQ is cut into one chunk per question (each '## ' heading).
    - A long document is cut on its '## ' headings, or by size if it has none.
    """
    if doc_type != "faq" and len(text) <= MAX_CHUNK_CHARS:
        return [text]

    sections = re.split(r"\n(?=## )", text)
    if len(sections) == 1:
        return split_by_size(text)

    title = sections[0].splitlines()[0]  # "# Title" -> repeated in every chunk
    pieces = []
    for section in sections[1:]:
        piece = title + "\n\n" + section
        pieces.extend(split_by_size(piece) if len(piece) > MAX_CHUNK_CHARS else [piece])
    return pieces


def chunk_documents(documents):
    chunks = []
    for doc in documents:
        pieces = split_document(doc["text"], doc["metadata"].get("type", ""))
        for i, piece in enumerate(pieces):
            # ChromaDB only accepts simple values in the metadata (no lists)
            metadata = {k: (", ".join(map(str, v)) if isinstance(v, list) else v)
                        for k, v in doc["metadata"].items()
                        if isinstance(v, (str, int, float, bool, list))}
            metadata["source"] = doc["source"]
            metadata["folder"] = doc["id"].split("/")[0]
            chunks.append({
                "id": doc["id"] if len(pieces) == 1 else f"{doc['id']}#{i + 1}",
                "text": piece,
                "metadata": metadata,
            })
    print(f"Step 2: {len(documents)} documents -> {len(chunks)} chunks")
    return chunks


# ==========================================================
# STEP 3: Embeddings
# ==========================================================
_embedder = None


def get_embedder():
    """Load the embedding model once (about 1 GB, downloaded the first time)."""
    global _embedder
    if _embedder is None:
        from sentence_transformers import SentenceTransformer
        _embedder = SentenceTransformer(EMBEDDING_MODEL)
    return _embedder


def embed_texts(texts):
    vectors = get_embedder().encode(["passage: " + t for t in texts],
                                    normalize_embeddings=True, show_progress_bar=True)
    print(f"Step 3: {len(vectors)} embeddings of size {len(vectors[0])}")
    return vectors.tolist()


def embed_query(question):
    return get_embedder().encode(["query: " + question], normalize_embeddings=True).tolist()


# ==========================================================
# STEP 4: Vector database (ChromaDB)
# ==========================================================
def get_collection(rebuild=False):
    """Open the ChromaDB collection. Build it if it is empty or if rebuild=True."""
    import chromadb
    client = chromadb.PersistentClient(path=CHROMA_FOLDER)

    if rebuild:
        try:
            client.delete_collection(COLLECTION_NAME)
        except Exception:
            pass  # it did not exist yet

    # cosine space: similarity = 1 - distance
    collection = client.get_or_create_collection(COLLECTION_NAME, metadata={"hnsw:space": "cosine"})
    if collection.count() == 0:
        build_index(collection)
    return collection


def build_index(collection):
    """Steps 1 to 4 in a row: load -> chunk -> embed -> store."""
    chunks = chunk_documents(load_documents())
    collection.add(
        ids=[c["id"] for c in chunks],
        documents=[c["text"] for c in chunks],
        metadatas=[c["metadata"] for c in chunks],
        embeddings=embed_texts([c["text"] for c in chunks]),
    )
    print(f"Step 4: stored {collection.count()} chunks in ChromaDB")


def add_file(collection, path):
    """Add one new file to the vector database (no need to rebuild everything)."""
    document = load_file(path)
    if document is None:
        return 0
    remove_file(collection, document["source"])  # same name uploaded again -> replace it
    chunks = chunk_documents([document])
    collection.add(
        ids=[c["id"] for c in chunks],
        documents=[c["text"] for c in chunks],
        metadatas=[c["metadata"] for c in chunks],
        embeddings=embed_texts([c["text"] for c in chunks]),
    )
    return len(chunks)


def remove_file(collection, source):
    """Remove all the chunks of one file from the vector database."""
    collection.delete(where={"source": source})


# ==========================================================
# STEP 5: Semantic search
# ==========================================================
def find_budget(question):
    """'something under 5,000 F' -> 5000. None when there is no budget in the question."""
    match = re.search(r"(?:under|below|less than|up to|max|budget(?: is| of)?|moins de)\s*:?\s*([\d\s,.]+)",
                      question, re.I)
    if not match:
        return None
    number = int(re.sub(r"\D", "", match.group(1)) or 0)
    return number if number >= 100 else None


def query_db(collection, query_vector, n, where=None):
    """Ask ChromaDB for the n closest chunks. Returns a list of dicts."""
    results = collection.query(query_embeddings=query_vector, n_results=n, where=where)
    chunks = []
    for chunk_id, text, metadata, distance in zip(results["ids"][0], results["documents"][0],
                                                  results["metadatas"][0], results["distances"][0]):
        chunks.append({"id": chunk_id, "text": text, "metadata": metadata,
                       "similarity": round(1 - distance, 3)})
    return chunks


def search(question, collection, top_k=TOP_K):
    """
    Returns the top_k chunks closest to the question, plus the closest menu section.
    If the question has a budget, we use the metadata to keep only the dishes
    that cost less than the budget.
    """
    query_vector = embed_query(question)
    where = None
    budget = find_budget(question)
    if budget:
        where = {"$and": [{"type": "menu_item"}, {"price_min": {"$lte": budget}}]}
    chunks = query_db(collection, query_vector, top_k, where)

    # A menu section lists all its dishes with their prices. It helps with questions
    # like "the cheapest pizza" or "which juices do you have", so we always add the best one.
    best_section = query_db(collection, query_vector, 1, where={"type": "menu_section"})
    found_ids = [c["id"] for c in chunks]
    chunks += [c for c in best_section if c["id"] not in found_ids]
    return chunks


# ==========================================================
# STEP 6: LLM integration (prompt + DeepSeek)
# ==========================================================
def build_messages(question, chunks, history):
    """System prompt (waiter rules + retrieved chunks) + last messages + new question."""
    context = "\n\n".join(f"[{i}] ({c['metadata']['source']})\n{c['text']}"
                          for i, c in enumerate(chunks, 1))
    with open(SYSTEM_PROMPT_FILE, encoding="utf-8") as f:
        system_prompt = f.read().replace("{{context}}", context)

    messages = [{"role": "system", "content": system_prompt}]
    messages += history[-6:]  # the last 3 exchanges, so follow-up questions make sense
    messages.append({"role": "user", "content": question})
    return messages


def ask_llm(messages, temperature=TEMPERATURE):
    if not DEEPSEEK_API_KEY:
        return "(No DEEPSEEK_API_KEY in the .env file, so the LLM cannot answer.)"
    from openai import OpenAI
    client = OpenAI(api_key=DEEPSEEK_API_KEY, base_url=DEEPSEEK_BASE_URL)
    try:
        response = client.chat.completions.create(model=DEEPSEEK_MODEL, messages=messages,
                                                  temperature=temperature, max_tokens=MAX_TOKENS)
        return response.choices[0].message.content.strip()
    except Exception as e:
        return f"Sorry, the LLM did not answer ({e})."


# ==========================================================
# STEP 7: Grounded answer (answer + sources)
# ==========================================================
def add_dollars(text):
    """Add the dollar price after every F CFA price: '4,500 F CFA' -> '4,500 F CFA (≈ $7.50)'.
    Done in Python, so the conversion is always right (the LLM is bad at maths)."""
    def convert(match):
        amount = int(re.sub(r"\D", "", match.group(1)))
        return f"{match.group(0)} (≈ ${amount / USD_RATE:,.2f})"
    pattern = r"(\d{1,3}(?:[ ,.\u202f\u00a0]\d{3})+|\d+)\s*(?:F\s?CFA|FCFA|XOF)(?!\s*\(≈)"
    return re.sub(pattern, convert, text)


def answer_question(question, collection, history=None, top_k=TOP_K, temperature=TEMPERATURE):
    """
    One full RAG turn. Returns everything, so the Streamlit page can show each step.
    For a follow-up like "and for Vallon?" we add the previous question to the search.
    """
    history = history or []
    previous = [m["content"] for m in history if m["role"] == "user"]
    search_query = f"{previous[-1]} {question}" if previous else question

    chunks = search(search_query, collection, top_k)
    messages = build_messages(question, chunks, history)
    answer = add_dollars(ask_llm(messages, temperature))
    sources = sorted({c["metadata"]["source"] for c in chunks})
    return {"search_query": search_query, "chunks": chunks, "messages": messages,
            "answer": answer, "sources": sources}


def main():
    collection = get_collection(rebuild="--rebuild" in sys.argv)
    print("\nWelcome to RESTO24! Ask about the menu, prices or delivery. Type 'exit' to quit.")
    history = []
    while True:
        question = input("\nYou: ").strip()
        if question.lower() in ["exit", "quit"]:
            break
        if not question:
            continue
        result = answer_question(question, collection, history)
        print(f"\nWaiter: {result['answer']}")
        print(f"Sources: {', '.join(result['sources'])}")
        history += [{"role": "user", "content": question},
                    {"role": "assistant", "content": result["answer"]}]


if __name__ == "__main__":
    main()
