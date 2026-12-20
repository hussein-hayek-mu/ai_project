import streamlit as st
import pandas as pd
import rag_bridge

st.title("📚 Knowledge Base")
st.caption("Staff only: the documents the AI waiter uses to answer (RAG).")

docs, chunk_count = rag_bridge.knowledge_base_summary()
df = pd.DataFrame(docs)

# ---------- What is in the index ----------
col1, col2, col3 = st.columns(3)
col1.metric("📄 Documents", len(docs), border=True)
col2.metric("🧩 Chunks in the vector database", chunk_count, border=True)
col3.metric("📤 Uploaded from this page", len(rag_bridge.list_uploaded_files()), border=True)

left, right = st.columns([3, 2])
with left:
    st.subheader("Indexed documents")
    folder = st.selectbox("Folder", ["All"] + sorted(df["folder"].unique()))
    shown = df if folder == "All" else df[df["folder"] == folder]
    st.dataframe(shown, hide_index=True, height=300)
with right:
    st.subheader("Documents per folder")
    st.bar_chart(df["folder"].value_counts())
    st.caption("items = one dish each · sections = one menu section each · "
               "zones = one delivery area each · general = info, FAQ, prices")

# ---------- Upload ----------
st.subheader("➕ Add documents")
st.write("Upload extra documents (opening-hours change, new promotion, policy...). "
         "They are saved in `documents/uploads/` and the index is rebuilt automatically.")
with st.form("upload_form", clear_on_submit=True):
    files = st.file_uploader("Choose documents", type=["pdf", "txt", "md", "docx"], accept_multiple_files=True)
    submitted = st.form_submit_button("📥 Add to knowledge base")

if submitted:
    if not files:
        st.warning("Please choose at least one file.")
    else:
        names = [rag_bridge.save_uploaded_file(f) for f in files]
        with st.spinner("Indexing the new documents..."):
            rag_bridge.refresh_index()
        st.success(f"✅ Added and indexed: {', '.join(names)}")
        st.rerun()

uploaded = rag_bridge.list_uploaded_files()
if uploaded:
    st.write("Uploaded files: " + ", ".join(f"`{u}`" for u in uploaded))
    if st.button("🗑️ Remove uploaded files"):
        rag_bridge.remove_uploaded_files()
        with st.spinner("Rebuilding the index..."):
            rag_bridge.refresh_index()
        st.rerun()

with st.expander("🔧 Maintenance"):
    st.write("The index is rebuilt automatically when a document changes. "
             "Use this only if something looks wrong.")
    if st.button("Rebuild the whole index"):
        with st.spinner("Rebuilding (about a minute)..."):
            rag_bridge.rebuild_index()
        st.success("Index rebuilt.")

# ---------- Test search ----------
with st.expander("🔎 Test the search (no AI answer, free)", expanded=True):
    col1, col2 = st.columns([3, 1], vertical_alignment="bottom")
    query = col1.text_input("Search the documents", placeholder="e.g. cheapest pizza, delivery to Vallon")
    top_k = col2.number_input("Results", 1, 10, 6)
    if query:
        for i, chunk in enumerate(rag_bridge.search_documents(query, top_k), 1):
            st.markdown(f"**{i}. {chunk['metadata'].get('source', chunk['id'])}** · `{chunk['id']}`")
            st.caption(chunk["text"][:400] + ("…" if len(chunk["text"]) > 400 else ""))
