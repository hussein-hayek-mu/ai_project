#pip install sentence-transformers
from sentence_transformers import SentenceTransformer
import numpy as np

_model = None

# RESTO24: a multilingual model, because the customers ask in English and the documents
# are in French (all-MiniLM-L6-v2 found the right document for 14/21 test questions,
# this model for 21/21). It wants "query: " / "passage: " before the texts (rag_step_by_step.py adds them).
def get_embedder(model_name="intfloat/multilingual-e5-base"):
    global _model
    if _model is None:
        _model = SentenceTransformer(model_name)
    return _model

def embed_texts(texts):
    """Return list of vectors (numpy arrays) for a list of texts."""
    print("\n" + "=" * 25)
    print("STEP 3: Embedding")
    print("=" * 25)

    model = get_embedder()

    # Create embeddings
    embeddings = model.encode(
        texts,
        show_progress_bar=True,
        batch_size=32
        )
    
    print(f"✓ Embeddings created")
    print(f"  - Shape: {embeddings.shape}")
    print(f"  - Each chunk is now a {embeddings.shape[1]}-dimensional vector")
    
    return embeddings
    
