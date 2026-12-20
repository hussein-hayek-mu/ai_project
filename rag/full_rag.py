"""
RESTO24 AI waiter - RAG pipeline (English conversation, French knowledge base).

Usage:
    python full_rag.py             # chat with the waiter (builds the index on first run)
    python full_rag.py --rebuild   # force a full re-index
    python full_rag.py --debug     # also show every step: retrieved chunks, prompt, ...

Steps (same structure as before):
    1. load the documents        (recursive, .md front matter -> metadata)
    2. chunk the documents       (one document = one chunk, split only the big ones)
    3. embeddings                (multilingual model: English questions, French documents)
    4. vector db                 (ChromaDB, rebuilt automatically when documents change)
    5. user question             (+ rewrite follow-ups into standalone questions)
    6. similarity search         (hybrid: vectors + keywords, + metadata filters)
    7. prompt                    (RESTO24 system prompt + context + conversation history)
    8. call the LLM              (DeepSeek, low temperature)
"""
import os
import re
import sys
import json
import math
import hashlib
import argparse
import unicodedata
from collections import Counter

# The heavy libraries (sentence_transformers -> PyTorch: ~7 s, chromadb: ~2 s, openai) are
# imported INSIDE the functions that need them ("lazy imports"), so that importing this
# file is fast. The Streamlit menu pages only need parse_front_matter() and must not wait.
from dotenv import load_dotenv

# Print French characters safely in the Windows console.
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

# configurations:
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.abspath(os.path.join(BASE_DIR, ".."))
DOCUMENTS_FOLDER = os.path.join(PROJECT_DIR, "documents")
CHROMA_PERSIST_DIR = os.path.join(BASE_DIR, "chroma_persist")
SYSTEM_PROMPT_FILE = os.path.join(BASE_DIR, "system_prompt_en.md")
COLLECTION_NAME = "resto24_waiter"

# Multilingual model: customers write in English, the documents are in French.
# The e5 models expect "query: " / "passage: " in front of the texts.
EMBEDDING_MODEL = "intfloat/multilingual-e5-base"
QUERY_PREFIX = "query: "
PASSAGE_PREFIX = "passage: "

MAX_CHUNK_CHARS = 2500      # documents up to this size stay whole (all but the price list and the menu overview)
CHUNK_OVERLAP = 200         # only used for long unstructured files (txt / pdf / docx)
TOP_K = 6
VECTOR_GUARANTEED = 3       # the best 3 vector results are always kept
KEYWORD_GUARANTEED = 2      # the best 2 keyword results are always kept
MAX_HISTORY_MESSAGES = 8    # last 4 exchanges (customer + waiter) sent to the LLM
TEMPERATURE = 0.2
MAX_TOKENS = 1000
CANDIDATES = 20             # results taken from each search (vector / keyword) before fusing
RRF_K = 60                  # constant of Reciprocal Rank Fusion
INDEX_VERSION = "2"         # bump to force a re-index after changing the chunking code

load_dotenv(os.path.join(PROJECT_DIR, ".env"))
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")
DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL")
DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL")

DEBUG = False


def banner(title, always=False):
    if DEBUG or always:
        print("\n" + "=" * 60)
        print(title)
        print("=" * 60)


def log(*args, always=False):
    if DEBUG or always:
        print(*args)


# step1: load the docs
SUPPORTED_EXTS = {".md", ".txt", ".docx", ".pdf"}
FRONT_MATTER_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n(.*)$", re.S)


def parse_front_matter(raw):
    """
    Split the '---' header at the top of a .md file from its body.
    The values in these files are JSON-compatible ("text", 4500, true, ["a", "b"]),
    so each one is read with json.loads (no YAML library needed).
    Returns: (metadata dict, body text)
    """
    raw = raw.lstrip("﻿")
    match = FRONT_MATTER_RE.match(raw)
    if not match:
        return {}, raw

    header, body = match.groups()
    metadata = {}
    for line in header.splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        value = value.strip()
        try:
            metadata[key.strip()] = json.loads(value)
        except json.JSONDecodeError:
            metadata[key.strip()] = value.strip('"')
    return metadata, body.strip()


def read_file(file_path, ext):
    if ext in {".md", ".txt"}:
        with open(file_path, "r", encoding="utf-8") as f:
            return f.read()
    if ext == ".docx":
        from docx import Document
        return "\n".join(p.text for p in Document(file_path).paragraphs)
    if ext == ".pdf":
        from PyPDF2 import PdfReader
        return "\n".join(page.extract_text() or "" for page in PdfReader(file_path).pages)
    return ""


def list_document_files(folder_path):
    """All supported files in the folder AND its subfolders, in a stable order."""
    paths = []
    for root, dirs, files in os.walk(folder_path):
        dirs.sort()
        for name in sorted(files):
            if os.path.splitext(name)[1].lower() in SUPPORTED_EXTS:
                paths.append(os.path.join(root, name))
    return paths


def load_documents_from_folder(folder_path):
    """
    Load every supported document (MD, TXT, DOCX, PDF) from a folder, recursively.
    Returns: list of dicts with keys:
        'doc_id'   - path without extension, e.g. 'items/burger-snacks/cheese-burger'
        'content'  - the text (without the front matter)
        'metadata' - the front matter (type, tab, section, price_min, ...)
        'source', 'length', 'file_type'
    """
    banner("STEP 1: Loading documents from a folder", always=True)

    documents = []
    if not os.path.isdir(folder_path):
        print(f"Error: {folder_path} is not a valid directory.")
        return documents

    for file_path in list_document_files(folder_path):
        ext = os.path.splitext(file_path)[1].lower()
        rel_path = os.path.relpath(file_path, folder_path).replace("\\", "/")
        try:
            raw = read_file(file_path, ext)
            metadata, content = parse_front_matter(raw) if ext == ".md" else ({}, raw.strip())
            if not content:
                continue
            documents.append({
                "doc_id": os.path.splitext(rel_path)[0],
                "content": content,
                "metadata": metadata,
                "source": rel_path,
                "length": len(content),
                "file_type": ext.lstrip("."),
            })
            log(f"Loaded: {rel_path} ({len(content)} characters)")
        except Exception as e:
            print(f"Error loading {rel_path}: {e}")

    by_folder = {}
    for d in documents:
        folder = d["doc_id"].split("/")[0]
        by_folder[folder] = by_folder.get(folder, 0) + 1
    print(f"Total documents loaded: {len(documents)}  {by_folder}")
    return documents


# step 2: chunk the docs
def chunk_text(text, chunk_size=MAX_CHUNK_CHARS, overlap=CHUNK_OVERLAP):
    """Fixed-size character chunks: last resort for long unstructured text."""
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end].strip())
        start = end - overlap
    return [c for c in chunks if c]


def get_title(lines):
    return next((l[2:].strip() for l in lines if l.startswith("# ")), "")


def split_markdown_table(text, max_chars):
    """
    Split a big markdown table (e.g. the full price list) into pieces.
    Rows are grouped by their first column (the menu tab) when that column has few
    distinct values; each piece repeats the title, the intro and the table header.
    """
    lines = text.splitlines()
    table_idx = [i for i, l in enumerate(lines) if l.lstrip().startswith("|")]
    if len(table_idx) < 3:
        return None

    start = table_idx[0]
    header = lines[start:start + 2]
    rows = [l for l in lines[start + 2:] if l.lstrip().startswith("|")]
    title = get_title(lines)
    intro = "\n".join(l for l in lines[:start] if l.strip() and not l.startswith("# "))

    first_cells = [r.strip().strip("|").split("|")[0].strip() for r in rows]
    groups = {}
    if len(set(first_cells)) <= max(1, len(rows) // 3):
        for cell, row in zip(first_cells, rows):
            groups.setdefault(cell, []).append(row)
    else:
        groups[""] = rows

    pieces = []
    for group, group_rows in groups.items():
        head = f"# {title}" + (f" – {group}" if group else "") + "\n\n"
        head += (intro + "\n\n" if intro else "") + "\n".join(header)
        current = []
        for row in group_rows:
            if current and len(head) + sum(len(r) + 1 for r in current) + len(row) > max_chars:
                pieces.append(head + "\n" + "\n".join(current))
                current = []
            current.append(row)
        if current:
            pieces.append(head + "\n" + "\n".join(current))
    return pieces


def split_by_headings(text, max_chars, pack=True):
    """
    Split on '## ' headings. With pack=True, neighbouring sections are packed together
    up to max_chars; with pack=False every heading becomes its own chunk (used for the FAQ).
    Each piece starts with the document title so it makes sense on its own.
    """
    sections = [s.strip() for s in re.split(r"\n(?=## )", text)]
    if len(sections) < 2:
        return None
    title = get_title(text.splitlines())
    prefix = f"# {title}\n\n" if title else ""

    if not pack:
        intro = sections[0]
        pieces = [prefix + s for s in sections[1:]]
        if intro.replace(f"# {title}", "").strip():   # keep the intro only if it has content
            pieces.insert(0, intro)
    else:
        pieces, current = [], sections[0]
        for section in sections[1:]:
            if len(current) + len(section) + 2 <= max_chars:
                current += "\n\n" + section
            else:
                pieces.append(current)
                current = prefix + section
        pieces.append(current)

    result = []
    for p in pieces:
        result.extend([p] if len(p) <= max_chars else chunk_text(p, max_chars))
    return result


def split_document(text, metadata=None, max_chars=MAX_CHUNK_CHARS):
    """
    One document = one chunk. Exceptions:
    - the FAQ is split into one chunk per question (13 different topics in one vector
      would match none of them well);
    - documents larger than max_chars are split along their structure.
    """
    if (metadata or {}).get("type") == "faq":
        pieces = split_by_headings(text, max_chars, pack=False)
        if pieces:
            return pieces
    if len(text) <= max_chars:
        return [text]
    return (split_markdown_table(text, max_chars)
            or split_by_headings(text, max_chars)
            or chunk_text(text, max_chars))


def clean_metadata(metadata):
    """ChromaDB only accepts str / int / float / bool values: join lists, drop the rest."""
    clean = {}
    for key, value in metadata.items():
        if isinstance(value, list):
            clean[key] = ", ".join(str(v) for v in value)
        elif isinstance(value, (str, int, float, bool)):
            clean[key] = value
    return clean


def chunk_documents(documents, max_chars=MAX_CHUNK_CHARS):
    banner("STEP 2: Chunking documents", always=True)

    all_chunks = []
    for doc in documents:
        pieces = split_document(doc["content"], doc["metadata"], max_chars)
        for i, piece in enumerate(pieces):
            metadata = clean_metadata(doc["metadata"])
            metadata.update({
                "source": doc["source"],
                "doc_id": doc["doc_id"],
                "folder": doc["doc_id"].split("/")[0],
                "chunk_index": i,
                "chunk_count": len(pieces),
            })
            metadata.setdefault("type", doc["file_type"])
            all_chunks.append({
                "id": doc["doc_id"] if len(pieces) == 1 else f"{doc['doc_id']}#{i + 1}",
                "text": piece,
                "metadata": metadata,
            })
        if len(pieces) > 1:
            print(f"  Split {doc['source']} into {len(pieces)} chunks")

    print(f"Total chunks created: {len(all_chunks)} (from {len(documents)} documents)")
    return all_chunks


# step 3: embeddings
_model = None


def get_embedder(model_name=EMBEDDING_MODEL):
    global _model
    if _model is None:
        print(f"Loading embedding model '{model_name}'...")
        from sentence_transformers import SentenceTransformer
        _model = SentenceTransformer(model_name)
    return _model


def embed_texts(texts):
    """Embed document chunks. Returns a numpy array (one normalised vector per text)."""
    banner("STEP 3: Embedding", always=True)
    embeddings = get_embedder().encode(
        [PASSAGE_PREFIX + t for t in texts],
        batch_size=16,
        show_progress_bar=True,
        normalize_embeddings=True,
    )
    print(f"Embeddings created - shape {embeddings.shape} "
          f"(each chunk is a {embeddings.shape[1]}-dimensional vector)")
    return embeddings


def embed_query(query):
    return get_embedder().encode(
        [QUERY_PREFIX + query], normalize_embeddings=True
    ).tolist()


# step 4: vector db
_vector_db_client = None


def get_vector_db_client(persist_directory=CHROMA_PERSIST_DIR):
    global _vector_db_client
    if _vector_db_client is None:
        import chromadb
        _vector_db_client = chromadb.PersistentClient(path=persist_directory)
    return _vector_db_client


def compute_fingerprint(folder_path=DOCUMENTS_FOLDER):
    """Hash of every document + the indexing settings. Changes when anything changes."""
    h = hashlib.sha256()
    h.update(f"{INDEX_VERSION}|{EMBEDDING_MODEL}|{MAX_CHUNK_CHARS}|{CHUNK_OVERLAP}".encode())
    for path in list_document_files(folder_path):
        h.update(os.path.relpath(path, folder_path).replace("\\", "/").encode())
        with open(path, "rb") as f:
            h.update(f.read())
    return h.hexdigest()[:16]


def get_db_collection(rebuild=False, collection_name=COLLECTION_NAME):
    """
    Open the collection, and (re)build it when needed:
    - it does not exist or is empty,
    - --rebuild was passed,
    - the documents or the indexing settings changed (fingerprint mismatch).
    """
    client = get_vector_db_client()
    fingerprint = compute_fingerprint()

    try:
        collection = client.get_collection(name=collection_name)
    except Exception:
        collection = None

    if collection is not None:
        stored = (collection.metadata or {}).get("fingerprint")
        reason = None
        if rebuild:
            reason = "--rebuild requested"
        elif collection.count() == 0:
            reason = "collection is empty"
        elif stored != fingerprint:
            reason = "documents or settings changed since the last index"
        if reason is None:
            print(f"Index is up to date ({collection.count()} chunks in '{collection_name}').")
            return collection
        print(f"Rebuilding the index: {reason}.")
        client.delete_collection(name=collection_name)

    collection = client.create_collection(
        name=collection_name,
        metadata={
            "hnsw:space": "cosine",  # so 1 - distance = cosine similarity
            "fingerprint": fingerprint,
            "embedding_model": EMBEDDING_MODEL,
        },
    )
    index_documents(collection)
    return collection


def index_documents(collection):
    """Load, chunk, embed and store the documents."""
    global _bm25
    _bm25 = None  # the keyword index is rebuilt from the new chunks
    documents = load_documents_from_folder(DOCUMENTS_FOLDER)
    chunks = chunk_documents(documents)
    embeddings = embed_texts([c["text"] for c in chunks])

    banner("STEP 4: Store in vector DB", always=True)
    collection.add(
        ids=[c["id"] for c in chunks],
        documents=[c["text"] for c in chunks],
        embeddings=embeddings.tolist(),
        metadatas=[c["metadata"] for c in chunks],
    )
    print(f"Stored {len(chunks)} chunks in collection '{collection.name}'")


# step 5: user question (+ standalone rewrite for follow-ups)
def get_user_question():
    return input("\nYou: ")


CONDENSE_PROMPT = """You help a restaurant search engine.
Rewrite the customer's latest message as ONE standalone question in English that can be
understood without the conversation (replace "it", "that", "and for ...?" with what they refer to).
Keep dish names, neighbourhood names and amounts. Output only the question.

Conversation:
{history}

Latest message: {question}

Standalone question:"""


def make_standalone_question(question, history):
    """
    Follow-up questions ("And for 6,000 F?") don't contain what they refer to, so
    searching with them alone finds the wrong documents. Ask the LLM to rewrite them.
    Without an API key (or if the call fails), add the previous customer message instead.
    """
    if not history:
        return question

    previous_user = next((m["content"] for m in reversed(history) if m["role"] == "user"), "")
    fallback = f"{previous_user} {question}".strip()
    if not DEEPSEEK_API_KEY:
        return fallback

    recent = history[-4:]
    transcript = "\n".join(
        f"{'Customer' if m['role'] == 'user' else 'Waiter'}: {m['content'][:500]}" for m in recent
    )
    try:
        response = get_llm_client().chat.completions.create(
            model=DEEPSEEK_MODEL,
            messages=[{"role": "user", "content": CONDENSE_PROMPT.format(
                history=transcript, question=question)}],
            temperature=0,
            max_tokens=100,
        )
        rewritten = (response.choices[0].message.content or "").strip()
        return rewritten or fallback
    except Exception as e:
        log(f"Could not rewrite the question ({e}); using fallback.")
        return fallback


# step 6: similarity search
PRICE_LIMIT_RE = re.compile(
    r"(?:under|below|less than|cheaper than|up to|at most|max(?:imum)?|no more than|"
    r"moins de|en dessous de)\s*(\d[\d\s.,]*)",
    re.I,
)


def detect_price_limit(query):
    """'something under 5,000 F' -> 5000 (None when the question has no budget)."""
    match = PRICE_LIMIT_RE.search(query)
    if not match:
        return None
    digits = re.sub(r"\D", "", match.group(1))
    value = int(digits) if digits else 0
    return value if value >= 100 else None


COMPARISON_RE = re.compile(
    r"\b(cheap\w*|least expensive|most expensive|expensive|pricie\w*|affordable|budget|"
    r"compare|comparison|price list|all (?:the )?prices|pas cher|moins cher|plus cher)\b",
    re.I,
)


def is_comparison_question(query):
    """'cheapest pizza', 'a cheap juice', 'most expensive dish'... need the summary tables."""
    return bool(COMPARISON_RE.search(query))


def run_query(collection, query_embedding, top_k, where=None):
    results = collection.query(
        query_embeddings=query_embedding,
        n_results=top_k,
        where=where,
    )
    return [
        {"id": i, "text": d, "metadata": m, "similarity": 1 - dist}
        for i, d, m, dist in zip(results["ids"][0], results["documents"][0],
                                 results["metadatas"][0], results["distances"][0])
    ]


# --- keyword search (BM25), to complement the vector search on exact names ---
def tokenize(text):
    """lower-case, no accents, simple plural removal: 'Pizzas' -> 'pizza', 'Crêpe' -> 'crepe'."""
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    return [t[:-1] if len(t) > 3 and t.endswith("s") else t
            for t in re.findall(r"[a-z0-9]+", text)]


class BM25:
    """Small BM25 implementation (the classic keyword-ranking formula)."""

    def __init__(self, ids, texts, k1=1.5, b=0.75):
        self.ids, self.k1, self.b = ids, k1, b
        self.docs = [Counter(tokenize(t)) for t in texts]
        self.lengths = [sum(d.values()) for d in self.docs]
        self.avg_len = sum(self.lengths) / max(1, len(self.lengths))
        df = Counter(term for d in self.docs for term in d)
        n = len(self.docs)
        self.idf = {term: math.log(1 + (n - f + 0.5) / (f + 0.5)) for term, f in df.items()}

    def search(self, query, top_k):
        terms = [t for t in set(tokenize(query)) if t in self.idf]
        scores = []
        for i, doc in enumerate(self.docs):
            score = 0.0
            for t in terms:
                tf = doc.get(t, 0)
                if tf:
                    norm = tf + self.k1 * (1 - self.b + self.b * self.lengths[i] / self.avg_len)
                    score += self.idf[t] * tf * (self.k1 + 1) / norm
            if score > 0:
                scores.append((score, i))
        scores.sort(reverse=True)
        return [self.ids[i] for _, i in scores[:top_k]]


_bm25 = None


def get_keyword_index(collection):
    """Built from the chunks stored in ChromaDB, so both searches always see the same data."""
    global _bm25
    if _bm25 is None:
        data = collection.get(include=["documents", "metadatas"])
        _bm25 = BM25(data["ids"], data["documents"])
        _bm25.store = {i: {"id": i, "text": d, "metadata": m, "similarity": None}
                       for i, d, m in zip(data["ids"], data["documents"], data["metadatas"])}
    return _bm25


NAME_STOPWORDS = {"the", "a", "an", "and", "or", "in", "of", "to", "is", "it"}


def match_item_names(query, keyword, limit=2):
    """
    Menu items whose full official name is written in the question (uses the 'name'
    metadata): 'What's in the Formule Resto24?' -> items/petit-dejeuner/formule-resto24.
    English words like 'the' are ignored so they can't match the dish 'Thé'.
    """
    query_tokens = set(tokenize(query)) - NAME_STOPWORDS
    hits = []
    for cid, chunk in keyword.store.items():
        name = chunk["metadata"].get("name")
        if chunk["metadata"].get("type") != "menu_item" or not name:
            continue
        name_tokens = set(tokenize(name))
        if len(name_tokens) == 1 and len(next(iter(name_tokens))) <= 4:
            continue  # too short to be reliable on its own
        if name_tokens and name_tokens <= query_tokens:
            hits.append((len(name_tokens), cid))
    hits.sort(reverse=True)  # longest (most specific) names first
    return [cid for _, cid in hits[:limit]]


def hybrid_search(query, collection, query_embedding, top_k):
    """
    Vector search finds the meaning (English question -> French text);
    keyword search finds exact words ('Palmeraie', 'halal', 'quesadilla').
    The final list is, in order and without duplicates:
      1. menu items whose exact name is in the question,
      2. the best vector hits and the best keyword hits (each method keeps its strongest results),
      3. the rest by Reciprocal Rank Fusion of both rankings: score = sum of 1 / (60 + rank).
    """
    vector_hits = run_query(collection, query_embedding, CANDIDATES)
    keyword = get_keyword_index(collection)
    keyword_ids = keyword.search(query, CANDIDATES)
    vector_ids = [c["id"] for c in vector_hits]

    scores = {}
    for ranking in (vector_ids, keyword_ids):
        for rank, cid in enumerate(ranking):
            scores[cid] = scores.get(cid, 0) + 1 / (RRF_K + rank + 1)
    fused = sorted(scores, key=scores.get, reverse=True)

    ordered = (match_item_names(query, keyword) + vector_ids[:VECTOR_GUARANTEED]
               + keyword_ids[:KEYWORD_GUARANTEED] + fused)
    selected = []
    for cid in ordered:
        if cid not in selected:
            selected.append(cid)
        if len(selected) == top_k:
            break

    by_id = {c["id"]: c for c in vector_hits}
    return [by_id.get(cid) or keyword.store[cid] for cid in selected]


SUMMARY_TYPES = ["menu_section", "price_list"]


def search_summary_tables(query, collection, query_embedding, n):
    """
    The best section tables / price-list pieces for a comparison question.
    Vectors alone can confuse close words ('pizza' ~ 'pâtes'), so the vector ranking
    (filtered on the metadata type) is fused with the keyword ranking, like hybrid_search.
    """
    vector_ids = [c["id"] for c in run_query(collection, query_embedding, 6,
                                             where={"type": {"$in": SUMMARY_TYPES}})]
    keyword = get_keyword_index(collection)
    keyword_ids = [cid for cid in keyword.search(query, CANDIDATES * 3)
                   if keyword.store[cid]["metadata"].get("type") in SUMMARY_TYPES][:6]
    scores = {}
    for ranking in (vector_ids, keyword_ids):
        for rank, cid in enumerate(ranking):
            scores[cid] = scores.get(cid, 0) + 1 / (RRF_K + rank + 1)

    # A section whose name is in the question ('cheapest pizza' -> section "Pizza") comes first.
    query_tokens = set(tokenize(query)) - NAME_STOPWORDS
    named = [cid for cid, c in keyword.store.items()
             if c["metadata"].get("type") == "menu_section"
             and set(tokenize(c["metadata"].get("section", "x"))) <= query_tokens]

    best = []
    for cid in named + sorted(scores, key=scores.get, reverse=True):
        if cid not in best:
            best.append(cid)
    return [keyword.store[cid] for cid in best[:n]]


def retrieve_relevant_chunks(query, collection, top_k=TOP_K):
    """
    Hybrid search (vectors + keywords), plus two searches that use the metadata:
    - a budget in the question ("under 5,000 F") -> menu items with price_min <= budget;
    - a comparison question ("cheapest pizza") -> the section tables / price list.
    Returns: list of dicts {id, text, metadata, similarity, ...}
    """
    banner("STEP 6: Retrieve relevant chunks")
    query_embedding = embed_query(query)
    chunks = hybrid_search(query, collection, query_embedding, top_k)

    extra = []
    limit = detect_price_limit(query)
    if limit:
        log(f"Budget detected: {limit} F CFA -> menu items with price_min <= {limit}")
        extra += run_query(collection, query_embedding, top_k, where={
            "$and": [{"type": {"$eq": "menu_item"}}, {"price_min": {"$lte": limit}}]
        })
    if is_comparison_question(query):
        log("Comparison question -> adding section tables / price list")
        extra += search_summary_tables(query, collection, query_embedding, 2)

    if extra:
        seen = set()
        merged = []
        for c in extra + chunks:
            if c["id"] not in seen:
                seen.add(c["id"])
                merged.append(c)
        chunks = merged[:top_k + 3]

    for i, c in enumerate(chunks, 1):
        log(f"  {i}. {c['id']}")
    return chunks


# step 7: prompt
_system_prompt_template = None


def load_system_prompt():
    global _system_prompt_template
    if _system_prompt_template is None:
        with open(SYSTEM_PROMPT_FILE, "r", encoding="utf-8") as f:
            _system_prompt_template = f.read()
    return _system_prompt_template


def format_context(chunks):
    return "\n\n".join(
        f"[Document {i} – {c['metadata'].get('source', c['id'])}]\n{c['text']}"
        for i, c in enumerate(chunks, 1)
    )


def prepare_messages(query, retrieved_chunks, history):
    """
    System message = RESTO24 waiter rules + retrieved documents.
    Then the recent conversation, then the new customer message.
    """
    banner("STEP 7: Prepare the prompt")
    system = load_system_prompt().replace("{{context}}", format_context(retrieved_chunks))
    messages = [{"role": "system", "content": system}]
    messages += history[-MAX_HISTORY_MESSAGES:]
    messages.append({"role": "user", "content": query})
    log(f"System prompt: {len(system)} characters, history: "
        f"{len(messages) - 2} messages")
    if DEBUG:
        print(system)
    return messages


# step 8: call llm api
_llm_client = None


def get_llm_client():
    global _llm_client
    if _llm_client is None:
        from openai import OpenAI
        _llm_client = OpenAI(api_key=DEEPSEEK_API_KEY, base_url=DEEPSEEK_BASE_URL)
    return _llm_client


def generate_answer(messages, temperature=TEMPERATURE):
    """Send the messages to DeepSeek and return the waiter's reply."""
    banner("STEP 8: Generate answer with LLM")
    if not DEEPSEEK_API_KEY:
        return "(No DEEPSEEK_API_KEY set in .env - cannot generate an answer.)"
    try:
        response = get_llm_client().chat.completions.create(
            model=DEEPSEEK_MODEL,
            messages=messages,
            temperature=temperature,
            max_tokens=MAX_TOKENS,
        )
        return (response.choices[0].message.content or "").strip()
    except Exception as e:
        return f"Sorry, I can't answer right now (error calling DeepSeek: {e})."


def answer_question(question, history, collection, top_k=TOP_K, temperature=TEMPERATURE):
    """
    Full RAG turn. Returns {'answer', 'search_query', 'chunks'}. Does not modify history.
    top_k and temperature can be changed by the caller (e.g. the Streamlit AI Settings page).
    """
    search_query = make_standalone_question(question, history)
    if search_query != question:
        log(f"Standalone question for search: {search_query}")
    chunks = retrieve_relevant_chunks(search_query, collection, top_k=top_k)
    messages = prepare_messages(question, chunks, history)
    answer = generate_answer(messages, temperature=temperature)
    return {"answer": answer, "search_query": search_query, "chunks": chunks}


def main():
    global DEBUG
    parser = argparse.ArgumentParser(description="RESTO24 AI waiter (RAG)")
    parser.add_argument("--rebuild", action="store_true", help="force a full re-index")
    parser.add_argument("--debug", action="store_true", help="show every RAG step")
    args = parser.parse_args()
    DEBUG = args.debug

    collection = get_db_collection(rebuild=args.rebuild)
    get_embedder()  # load the model before the first question

    print("\n" + "-" * 60)
    print("Welcome to RESTO24! I'm your virtual waiter.")
    print("Ask me about the menu, prices, delivery or how to order.")
    print("Type 'reset' to start a new conversation, 'exit' to quit.")
    print("-" * 60)

    history = []
    while True:
        try:
            question = get_user_question().strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not question:
            continue
        if question.lower() in {"exit", "quit"}:
            break
        if question.lower() == "reset":
            history = []
            print("Waiter: Sure, let's start over. What can I get you?")
            continue

        result = answer_question(question, history, collection)
        print(f"\nWaiter: {result['answer']}")

        history.append({"role": "user", "content": question})
        history.append({"role": "assistant", "content": result["answer"]})

    print("\nThank you for visiting RESTO24. See you soon!")


if __name__ == "__main__":
    main()
