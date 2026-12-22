"""
RESTO24 AI waiter - the RAG pipeline, as the rest of the project uses it.

The RAG is the course code, one file per step:
    rag_step_1_loading.py     1. load the documents
    rag_step_2_chunking.py    2. split them into chunks
    rag_step_3_embeddings.py  3. turn every chunk into a vector
    rag_step_4_vector_db.py   4. store the vectors in ChromaDB
    rag_step_6_similarity.py  5-6. find the chunks closest to the question
    rag_step_7_prompt.py      7. prepare the prompt
    rag_step_8_call_llm.py    8. ask the LLM
    rag_step_by_step.py       all the steps in order, connected to our restaurant
    rag_resto24.py            settings + what our restaurant adds (metadata, budget, $ prices, waiter rules)

This file only gathers them in one place, so the Streamlit app and the multi-agent
workflow can simply write `import full_rag`.

Run it in the terminal (from this folder):
    python full_rag.py             # ask the waiter
    python full_rag.py --rebuild   # build the vector database again first
"""
from rag_resto24 import (BASE_DIR, PROJECT_DIR, DOCUMENTS_FOLDER, CHROMA_FOLDER, COLLECTION_NAME, MAX_TOKENS,
                         SUPPORTED_FILES, CHUNK_SIZE, CHUNK_OVERLAP, TOP_K, TEMPERATURE,
                         DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL, DEEPSEEK_MODEL, LLM_EXTRA_BODY, USD_RATE,
                         parse_front_matter, find_budget, add_dollars)
from rag_step_3_embeddings import get_embedder, embed_texts
from rag_step_by_step import (list_document_files, load_documents, get_collection, build_index,
                              add_file, remove_file, embed_query, search, answer_question, main)


if __name__ == "__main__":
    main()
