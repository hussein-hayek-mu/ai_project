"""
RESTO24 AI waiter - the course RAG, step by step, connected to our restaurant.

Steps 1 to 4 build the knowledge base (build_index), once:
    rag_step_1_loading -> rag_step_2_chunking -> rag_step_3_embeddings -> rag_step_4_vector_db
Steps 5 to 8 answer a question (answer_question):
    step 5 (embed the question) -> rag_step_6_similarity -> rag_step_7_prompt -> rag_step_8_call_llm

What we added to the course flow (and why):
- Step 1 runs on every subfolder of documents/ (items/, sections/, zones/, general/, uploads/),
  and the '---' header of each .md file becomes metadata (type, price, zone...).
- Step 2: every chunk keeps the metadata of its document, a readable id (e.g. zones/vallon)
  and the document title, so a cut chunk still says which dish it is about.
- The database is built only once, not at every run, and one uploaded file can be added alone.
- Step 6 keeps only the dishes under the customer's budget, and adds the closest menu section.
- Step 7: the waiter's rules and the conversation come before the course prompt.

Run it in the terminal (from this folder):
    python rag_step_by_step.py             # ask the waiter
    python rag_step_by_step.py --rebuild   # build the vector database again first
"""
import io
import os
import sys
import contextlib
from collections import Counter

from rag_step_1_loading import load_documents_from_folder
from rag_step_2_chunking import chunk_documents
from rag_step_3_embeddings import embed_texts, get_embedder
import rag_step_4_vector_db
from rag_step_4_vector_db import get_vector_db_client, get_db_collection
from rag_step_6_similarity import retrieve_relevant_chunks
from rag_step_7_prompt import prepare_prompt
from rag_step_8_call_llm import generate_answer
from rag_resto24 import (DOCUMENTS_FOLDER, CHROMA_FOLDER, COLLECTION_NAME, SUPPORTED_FILES,
                         CHUNK_SIZE, CHUNK_OVERLAP, TOP_K, TEMPERATURE,
                         DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL, DEEPSEEK_MODEL, MAX_TOKENS, LLM_EXTRA_BODY,
                         parse_front_matter, clean_metadata, find_budget, add_dollars, WAITER_RULES)


# ==========================================================
# STEP 1: load existing files
# ==========================================================
def list_document_files(folder=DOCUMENTS_FOLDER):
    """Every file the course loader can read, in the folder and all its subfolders."""
    file_paths = []
    for root, dirs, files in os.walk(folder):
        dirs.sort()
        file_paths += [os.path.join(root, f) for f in sorted(files)
                       if os.path.splitext(f)[1].lower() in SUPPORTED_FILES]
    return file_paths


def prepare_document(doc, folder=DOCUMENTS_FOLDER):
    """A document of the course loader + what our app needs: the '---' header as metadata,
    a short source (items/burger-snacks/cheese-burger.md) and an id (items/burger-snacks/cheese-burger)."""
    metadata, text = parse_front_matter(doc["content"])
    source = os.path.relpath(doc["source"], folder).replace("\\", "/")
    doc["content"] = text.strip()  # step 2 chunks the text without the header
    doc["text"] = doc["content"]   # the name the Streamlit app and the agents use
    doc["metadata"] = metadata
    doc["source"] = source
    doc["id"] = os.path.splitext(source)[0]
    return doc


def load_documents(folder=DOCUMENTS_FOLDER, show_steps=False):
    """Course step 1 on every subfolder. Returns the documents that have some text."""
    source_list = []
    output = sys.stdout if show_steps else io.StringIO()  # the app only needs the data, not 800 printed lines
    with contextlib.redirect_stdout(output):
        for root, dirs, files in os.walk(folder):
            dirs.sort()
            if any(os.path.splitext(f)[1].lower() in SUPPORTED_FILES for f in files):
                source_list += load_documents_from_folder(root)

    documents = [prepare_document(doc, folder) for doc in source_list]
    return [doc for doc in documents if doc["content"]]


# ==========================================================
# STEP 2: chunk the contents
# ==========================================================
def make_chunks(documents):
    """Course step 2, then every chunk gets an id, the title of its document and its metadata."""
    my_chunks_with_metadata = chunk_documents(documents, CHUNK_SIZE, CHUNK_OVERLAP)
    chunks_per_doc = Counter(chunk["doc_id"] for chunk in my_chunks_with_metadata)

    chunks = []
    for chunk in my_chunks_with_metadata:
        if not chunk["text"]:
            continue
        doc = documents[chunk["doc_id"]]

        # One chunk keeps the document id. Several chunks: id#1, id#2, ...
        if chunks_per_doc[chunk["doc_id"]] == 1:
            chunk_id = doc["id"]
        else:
            chunk_id = f"{doc['id']}#{chunk['chunk_id'] + 1}"

        # A cut chunk starts with the title of its document ("# Pizza Royale"),
        # so the search still knows which dish it is about.
        text = chunk["text"]
        title = doc["content"].splitlines()[0]
        if chunk["chunk_id"] > 0 and title.startswith("#"):
            text = title + "\n" + text

        metadata = clean_metadata(doc["metadata"])
        metadata["source"] = doc["source"]
        metadata["folder"] = doc["id"].split("/")[0]  # items, sections, zones, general or uploads
        metadata["doc_id"] = chunk["doc_id"]
        metadata["chunk_id"] = chunk["chunk_id"]

        chunks.append({"id": chunk_id, "text": text, "metadata": metadata})
    return chunks


# ==========================================================
# STEPS 3 and 4: generate embeddings and store into vector_db
# ==========================================================
def store_chunks(collection, chunks):
    # Prepare data for storage
    ids_list = []
    text_list = []
    metadata_list = []

    for chunk in chunks:
        ids_list.append(chunk["id"])
        text_list.append(chunk["text"])
        metadata_list.append(chunk["metadata"])

    # step 3: generate embeddings ("passage: " = this text is a document, for the e5 model)
    vectors_list = embed_texts(["passage: " + text for text in text_list])

    # step 4: store into vector_db
    collection.upsert(
        ids=ids_list,
        embeddings=vectors_list,
        documents=text_list,
        metadatas=metadata_list
    )
    print("\n" + "=" * 25)
    print(f"STEP 4: Embedding: successfully added {collection.count()} into vector database")
    print("=" * 25)


def build_index(collection):
    """Steps 1 to 4 in a row: load -> chunk -> embed -> store."""
    documents = load_documents(show_steps=True)
    store_chunks(collection, make_chunks(documents))


def get_collection(rebuild=False):
    """Open the vector database. Build it the first time, or again with rebuild=True."""
    client = get_vector_db_client(CHROMA_FOLDER)  # always the rag_full_all_steps/chroma_persist folder

    if rebuild:
        try:
            client.delete_collection(COLLECTION_NAME)
        except Exception:
            pass  # it did not exist yet
        rag_step_4_vector_db._my_db_collection = None  # forget the old collection

    my_rag_collection = get_db_collection(COLLECTION_NAME)

    # Built with another embedding model (another vector size)? Then build it again.
    if my_rag_collection.count() > 0:
        stored = my_rag_collection.get(limit=1, include=["embeddings"])["embeddings"][0]
        if len(stored) != get_embedder().get_embedding_dimension():
            return get_collection(rebuild=True)

    if my_rag_collection.count() == 0:
        build_index(my_rag_collection)
    return my_rag_collection


def add_file(collection, path):
    """Add one uploaded file to the vector database. Returns its number of chunks."""
    folder = os.path.dirname(path)
    with contextlib.redirect_stdout(io.StringIO()):
        loaded = load_documents_from_folder(folder)  # course step 1 on the uploads folder
    same_file = [doc for doc in loaded
                 if os.path.normcase(os.path.abspath(doc["source"])) == os.path.normcase(os.path.abspath(path))]
    documents = [prepare_document(doc) for doc in same_file]
    documents = [doc for doc in documents if doc["content"]]
    if not documents:
        return 0

    remove_file(collection, documents[0]["source"])  # same name uploaded again -> replace it
    chunks = make_chunks(documents)
    store_chunks(collection, chunks)
    return len(chunks)


def remove_file(collection, source):
    """Remove all the chunks of one file from the vector database."""
    collection.delete(where={"source": source})


# ==========================================================
# STEPS 5 and 6: embed the question and find the closest chunks
# ==========================================================
def embed_query(question):
    """step 5: the question becomes a vector ("query: " = this text is a question, for the e5 model)."""
    with contextlib.redirect_stdout(io.StringIO()):  # no STEP 3 banner for every question
        return embed_texts(["query: " + question])


def to_chunk_list(results):
    """The ChromaDB results of step 6 as a simple list of chunks (what the app shows)."""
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
    # step 5: generate the embeddings of the query
    question_vector = embed_query(question)

    # step 6: perform semantic / similarity search to get relevant chunks
    where = None
    budget = find_budget(question)
    if budget:
        where = {"$and": [{"type": "menu_item"}, {"price_min": {"$lte": budget}}]}
    chunks = to_chunk_list(retrieve_relevant_chunks(question_vector, collection, top_k, where))

    # A menu section lists all its dishes with their prices. It helps with questions
    # like "the cheapest pizza" or "which juices do you have", so we always add the best one.
    best_section = to_chunk_list(retrieve_relevant_chunks(question_vector, collection, 1,
                                                          where={"type": "menu_section"}))
    found_ids = [c["id"] for c in chunks]
    for section in best_section:
        if section["id"] not in found_ids:  # don't add it twice
            chunks.append(section)
    return chunks


# ==========================================================
# STEPS 5 to 8: one full answer
# ==========================================================
def answer_question(question, collection, history=None, top_k=TOP_K, temperature=TEMPERATURE):
    """
    One full RAG turn. Returns everything, so the Streamlit page can show each step.
    For a follow-up like "and for Vallon?" we add the previous question to the search.
    """
    history = history or []
    previous_questions = [m["content"] for m in history if m["role"] == "user"]
    if previous_questions:
        search_query = previous_questions[-1] + " " + question
    else:
        search_query = question

    # steps 5 + 6: semantic search
    result = search(search_query, collection, top_k)

    # step 7: prepare a prompt = the waiter's rules + the conversation + the course prompt
    # (every context section starts with its file name, so the answer can cite it)
    retrieved_chunks = [f"({c['metadata']['source']})\n{c['text']}" for c in result]
    conversation = ""
    for message in history[-6:]:  # the last 3 exchanges, so follow-up questions make sense
        speaker = "Customer" if message["role"] == "user" else "Waiter"
        conversation += f"{speaker}: {message['content']}\n"
    prompt = WAITER_RULES
    if conversation:
        prompt += "\nThe conversation so far:\n" + conversation
    prompt += "\n" + prepare_prompt(question, retrieved_chunks)

    # step 8: call deepseek and get an answer (with the dollar prices)
    if not DEEPSEEK_API_KEY:
        answer = "(No DEEPSEEK_API_KEY in the .env file, so the LLM cannot answer.)"
    else:
        answer = generate_answer(prompt, DEEPSEEK_API_KEY, temperature, DEEPSEEK_BASE_URL, DEEPSEEK_MODEL,
                                 MAX_TOKENS, LLM_EXTRA_BODY)
        if answer.startswith("Error calling DeepSeek API"):
            raise RuntimeError(answer)  # the app shows a polite "sorry" message
    answer = add_dollars(answer.strip())

    # grounded answer: the files the answer comes from
    sources = sorted({c["metadata"]["source"] for c in result})
    return {
        "search_query": search_query,
        "chunks": result,
        "messages": [{"role": "user", "content": prompt}],
        "answer": answer,
        "sources": sources,
    }


def main():
    # steps 1 to 4: load, chunk, embed and store (only the first time, or with --rebuild)
    my_rag_collection = get_collection(rebuild="--rebuild" in sys.argv)
    print("\nWelcome to RESTO24! Ask about the menu, prices or delivery. Type 'exit' to quit.")

    history = []
    while True:
        # step 5: write query
        user_question = input("\nEnter your questions / query here: whats in your mind today? ").strip()
        if user_question.lower() in ["exit", "quit"]:
            break
        if not user_question:
            continue

        # steps 5 to 8
        try:
            result = answer_question(user_question, my_rag_collection, history)
        except RuntimeError as error:
            print(f"\n{error}")
            continue
        print(f"\nWaiter: {result['answer']}")
        print(f"Sources: {', '.join(result['sources'])}")
        history += [{"role": "user", "content": user_question},
                    {"role": "assistant", "content": result["answer"]}]


if __name__ == "__main__":
    main()
