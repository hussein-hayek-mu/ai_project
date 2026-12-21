import streamlit as st
import pandas as pd
import backend
from backend import full_rag

st.title("📚 RAG Assistant")
st.write("Retrieval Augmented Generation, step by step: the AI answers **only** from the "
         "restaurant's documents, and shows where each answer comes from.")

collection = backend.load_rag()
chunks = backend.index_summary()
chunks_df = pd.DataFrame(chunks)

# ==========================================================
# PART 1: Building the knowledge base (steps 1 to 4)
# ==========================================================
st.header("Part 1 · Building the knowledge base")

col1, col2, col3, col4 = st.columns(4)
col1.metric("1️⃣ Documents loaded", chunks_df["source"].nunique(), border=True)
col2.metric("2️⃣ Chunks", len(chunks), border=True)
col3.metric("3️⃣ Vector size", len(full_rag.embed_query("test")[0]), border=True)
col4.metric("4️⃣ Vectors in ChromaDB", collection.count(), border=True)

left, right = st.columns([2, 3])
with left:
    with st.container(border=True):
        st.subheader("Chunks per folder")
        st.bar_chart(chunks_df["folder"].value_counts())
        st.caption("items = one dish each · sections = one menu section each · "
                   "zones = one delivery area each · general = info, FAQ, price list")
with right:
    with st.container(border=True):
        st.subheader("Look inside a chunk")
        folder = st.selectbox("Folder", sorted(chunks_df["folder"].unique()))
        chunk_id = st.selectbox("Chunk", chunks_df[chunks_df["folder"] == folder]["chunk"])
        chunk = chunks_df[chunks_df["chunk"] == chunk_id].iloc[0]
        st.caption(f"Source file: {chunk['source']} · {chunk['characters']} characters")
        st.text(chunk["text"][:1200])

with st.expander("➕ Add a document to the knowledge base"):
    st.write("Upload a new document (new promotion, opening hours...). "
             "It is saved in `documents/uploads/`, then the vector database is rebuilt.")
    files = st.file_uploader("Choose files", type=["md", "txt", "pdf"], accept_multiple_files=True)
    if st.button("📥 Add and rebuild the index", disabled=not files):
        names = [backend.save_uploaded_file(f) for f in files]
        with st.spinner("Rebuilding the vector database (about a minute)..."):
            backend.rebuild_index()
        st.success(f"Added: {', '.join(names)}")
        st.rerun()

# ==========================================================
# PART 2: Answering a question (steps 5 to 7)
# ==========================================================
st.header("Part 2 · Answering a question")

EXAMPLES = [
    "What pizzas do you have?",
    "Do you deliver to Vallon? How much is it?",
    "Something to drink under 3000 F?",
    "Can I pay with Wave?",
    "Do you have sushi?",
]

col1, col2 = st.columns([3, 1])
example = col1.selectbox("Pick an example or write your own question below", ["—"] + EXAMPLES)
top_k = col2.slider("Chunks to retrieve (top-k)", 1, 10, full_rag.TOP_K)
question = st.text_input("Your question", value="" if example == "—" else example)
temperature = st.slider("LLM temperature (low = precise, high = creative)", 0.0, 1.0, full_rag.TEMPERATURE, 0.1)

if st.button("🔎 Ask", type="primary", disabled=not question):
    st.session_state.rag_history.append(question)
    with st.spinner("Searching the documents and asking the LLM..."):
        st.session_state.rag_result = full_rag.answer_question(question, collection, top_k=top_k,
                                                               temperature=temperature)

# The last result is kept, so it stays on screen when another widget is used
if "rag_result" in st.session_state:
    result = st.session_state.rag_result

    # ----- Step 5: semantic search -----
    with st.container(border=True):
        st.subheader("5️⃣ Semantic search")
        st.write("The question is turned into a vector and compared with every chunk in ChromaDB.")
        st.write(f"Searched for: *{result['search_query']}*")
        budget = full_rag.find_budget(result["search_query"])
        if budget:
            st.info(f"💰 Budget found in the question: only dishes up to {budget:,} F CFA (metadata filter)")
        found = pd.DataFrame([{"chunk": c["id"], "source": c["metadata"]["source"],
                               "similarity": c["similarity"]} for c in result["chunks"]])
        left, right = st.columns(2)
        left.dataframe(found, hide_index=True)
        right.bar_chart(found.set_index("chunk")["similarity"], horizontal=True)

    # ----- Step 6: prompt sent to the LLM -----
    with st.container(border=True):
        st.subheader("6️⃣ Prompt sent to the LLM")
        st.write(f"Model: `{full_rag.DEEPSEEK_MODEL}` · the waiter's rules + the {len(result['chunks'])} chunks + the question.")
        with st.expander("See the full prompt"):
            for message in result["messages"]:
                st.markdown(f"**{message['role']}**")
                st.text(message["content"])

    # ----- Step 7: grounded answer -----
    with st.container(border=True):
        st.subheader("7️⃣ Grounded answer")
        st.markdown(result["answer"])
        st.caption("📎 Sources: " + " · ".join(result["sources"]))
