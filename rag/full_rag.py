from rag_resto24 import (BASE_DIR, DOCUMENTS_FOLDER, TOP_K, TEMPERATURE, USD_RATE,
                         DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL, DEEPSEEK_MODEL, LLM_EXTRA_BODY,
                         find_budget, add_dollars)
from rag_step_3_embeddings import get_embedder
from rag_step_by_step import (list_document_files, load_documents, get_collection, add_file, remove_file,
                              embed_query, search, answer_question, main)


if __name__ == "__main__":
    main()
