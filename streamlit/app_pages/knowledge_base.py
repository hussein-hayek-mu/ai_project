# Page "Knowledge Base" (staff only): upload documents for the RAG, see what is in
# the vector database, test the search and look inside the chunks.
import streamlit as st
import pandas as pd
import backend
from backend import full_rag
from store import STORE

st.title("📚 Knowledge Base")
st.caption("Staff only: the documents the AI waiter uses to answer (RAG). "
           "Customers can only get answers about what is here.")

collection = backend.load_rag()

# ---------- Upload form ----------
with st.form("upload_form", clear_on_submit=True):
    st.subheader("📥 Add documents")
    st.write("A new promotion, new opening hours, a new dish... (.md, .txt, .pdf, .docx, .csv, .json or .xlsx). "
             "Each file is cut into chunks, turned into vectors and stored in ChromaDB right away.")
    files = st.file_uploader("Choose documents", type=["md", "txt", "pdf", "docx", "csv", "json", "xlsx"],
                             accept_multiple_files=True)
    submitted = st.form_submit_button("📥 Add to knowledge base", type="primary")

if submitted:
    if not files:
        st.warning("Please choose at least one file.")
    for file in files:
        with st.spinner(f"Adding {file.name}..."):
            count = backend.add_uploaded_file(file)
        if count:
            st.success(f"✅ {file.name}: {count} chunk(s) added.")
        else:
            st.error(f"❌ {file.name}: no text could be read (scanned or protected file?). Nothing was added.")

# ---------- Documents ----------
chunks_df = pd.DataFrame(backend.index_summary())
uploads = backend.list_uploaded_files()

col1, col2, col3, col4 = st.columns(4)
col1.metric("1. Documents loaded", chunks_df["source"].nunique(), border=True)
col2.metric("2. Chunks", len(chunks_df), border=True)
col3.metric("3. Vector size", len(full_rag.embed_query("test")[0]), border=True)
col4.metric("4. Vectors in ChromaDB", collection.count(), border=True)

left, right = st.columns(2)
with left:
    with st.container(border=True, height="stretch"):
        st.subheader("📄 Uploaded documents")
        if not uploads:
            st.info("No uploaded documents yet. The 201 restaurant documents are always loaded.")
        else:
            chunk_counts = chunks_df[chunks_df["folder"] == "uploads"]["source"].value_counts()
            st.dataframe(pd.DataFrame([{"file": name, "chunks": chunk_counts.get(f"uploads/{name}", 0)}
                                       for name in uploads]), hide_index=True)
            col1, col2 = st.columns(2, vertical_alignment="bottom")
            to_remove = col1.selectbox("Remove a document", uploads)
            if col2.button("🗑️ Remove", width="stretch"):
                backend.delete_uploaded_file(to_remove)
                st.rerun()
with right:
    with st.container(border=True, height="stretch"):
        st.subheader("Chunks per folder")
        st.bar_chart(chunks_df["folder"].value_counts())
        st.caption("items = one dish each · sections = one menu section each · "
                   "zones = one delivery area each · general = info, FAQ, price list · "
                   "uploads = files added by the staff")

# ---------- Test the search (RAG steps 5 and 6 alone, without the LLM) ----------
with st.expander("🔎 Test the search", expanded=True):
    col1, col2 = st.columns(2, vertical_alignment="bottom")
    query = col1.text_input("Search the documents", placeholder="e.g. promotion ramadan, pizza under 6000")
    if col2.button("Search", width="stretch") and query:
        results = full_rag.search(query, collection, STORE["settings"]["top_k"])
        st.dataframe(pd.DataFrame([{"chunk": c["id"], "source": c["metadata"]["source"],
                                    "similarity": c["similarity"], "text": c["text"][:200]}
                                   for c in results]), hide_index=True)

with st.expander("🧩 Look inside a chunk"):
    col1, col2 = st.columns(2)
    folder = col1.selectbox("Folder", sorted(chunks_df["folder"].unique()))
    chunk_id = col2.selectbox("Chunk", chunks_df[chunks_df["folder"] == folder]["chunk"])
    chunk = chunks_df[chunks_df["chunk"] == chunk_id].iloc[0]
    st.caption(f"Source file: {chunk['source']} · {chunk['characters']} characters")
    st.text(chunk["text"][:1200])

with st.expander("🛠️ Maintenance"):
    st.write("Rebuild the whole vector database from the `documents/` folder (about a minute).")
    if st.button("🔄 Rebuild everything"):
        with st.spinner("Rebuilding the vector database..."):
            backend.rebuild_index()
        st.success("Done.")
