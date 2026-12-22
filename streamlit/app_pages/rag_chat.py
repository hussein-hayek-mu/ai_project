# Page "Ask the Waiter" (customers): a chat with the RAG waiter (rag/full_rag.py).
# Each answer shows its sources and how it was found (RAG steps 5 to 8).
import time
import traceback
import streamlit as st
import pandas as pd
import backend
from backend import full_rag
from store import STORE, log_question

EXAMPLES = [
    "What pizzas do you have?",
    "Do you deliver to Vallon?",
    "Something to drink under 3000 F?",
    "Can I pay with Wave?",
]
SORRY = "😕 Sorry, I can't reach the AI right now. Please try again in a moment."


def get_waiter_reply(question):
    """One full RAG turn (steps 5 to 8). Returns the message to show and keep."""
    history = [{"role": m["role"], "content": m["content"]} for m in st.session_state.rag_messages]
    settings = STORE["settings"]  # chosen by the staff on the AI Settings page
    start = time.time()
    try:
        result = full_rag.answer_question(question, backend.load_rag(), history,
                                          top_k=settings["top_k"], temperature=settings["temperature"])
    except Exception:
        traceback.print_exc()  # the real error, in the terminal that runs Streamlit
        return {"role": "assistant", "content": SORRY}  # internet or API problem
    return {
        "role": "assistant",
        "content": result["answer"],
        "seconds": round(time.time() - start, 1),
        "search_query": result["search_query"],
        "budget": full_rag.find_budget(result["search_query"]),
        "chunks": [{"context": f"[Context {i}]", "chunk": c["id"], "source": c["metadata"]["source"],
                    "similarity": c["similarity"]}
                   for i, c in enumerate(result["chunks"], 1)],
        "prompt": result["messages"][0]["content"],
        "sources": result["sources"],
    }


def show_reply(reply):
    st.markdown(reply["content"])
    if "chunks" not in reply:
        return  # the "sorry" message has no sources

    with st.expander(f"📚 Sources ({len(reply['sources'])})"):
        for source in reply["sources"]:
            st.markdown(f"- `{source}`")

    with st.expander(f"🔍 How the waiter found this answer ({reply['seconds']} s)"):
        st.markdown("**Steps 5 + 6 · The question becomes a vector, then semantic search in ChromaDB**")
        st.write(f"Searched for: *{reply['search_query']}*")
        if reply["budget"]:
            st.write(f"Budget found: only dishes up to {reply['budget']:,} F CFA (metadata filter)")
        st.dataframe(pd.DataFrame(reply["chunks"]), hide_index=True)
        st.markdown("**Step 7 · Prompt sent to the LLM**")
        st.write(f"The waiter's rules + {len(reply['chunks'])} context sections + the question.")
        st.text(reply["prompt"][:10000])
        st.markdown(f"**Step 8 · Answer from `{full_rag.DEEPSEEK_MODEL}`**, "
                    "citing the [Context n] sections in the table above.")


# ---------- Page ----------
st.title("💬 Ask the Waiter")
st.write("Ask about dishes, prices, delivery or payment. "
         "The waiter answers only from the restaurant's documents, and shows its sources.")

if st.sidebar.button("🗑️ Clear chat"):
    st.session_state.rag_messages = []

# ---------- Chat history ----------
for message in st.session_state.rag_messages:
    with st.chat_message(message["role"]):
        if message["role"] == "user":
            st.markdown(message["content"])
        else:
            show_reply(message)

# ---------- New question ----------
question = st.chat_input("Type your question...")

# Example buttons, shown only before the first question
if not st.session_state.rag_messages:
    st.write("Try one of these:")
    cols = st.columns(len(EXAMPLES))
    for col, example in zip(cols, EXAMPLES):
        if col.button(example, width="stretch"):
            question = example

if question:
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        with st.spinner("Searching the documents..."):
            reply = get_waiter_reply(question)

    st.session_state.rag_messages.append({"role": "user", "content": question})
    st.session_state.rag_messages.append(reply)
    log_question("Ask the Waiter", question)
    st.rerun()  # show the answer from the history, and hide the example buttons
