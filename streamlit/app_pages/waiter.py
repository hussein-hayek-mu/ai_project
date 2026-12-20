import streamlit as st
from datetime import datetime
from store import get_store
from rag_bridge import get_waiter_reply, load_rag

st.title("💬 Ask the Waiter")
st.write("Ask about dishes, ingredients, prices, delivery or how to order.")

EXAMPLES = [
    "What pizzas do you have?",
    "Something to drink under 3,000 F?",
    "Do you deliver to Riviera 3? How much is it?",
]

load_rag()  # loads the AI waiter once (cached for the whole server)


def show_reply(reply):
    st.markdown(reply["answer"])

    with st.expander(f"📚 Sources ({len(reply['sources'])})"):
        for source in reply["sources"]:
            st.markdown(f"**{source['document']}** · `{source['id']}`")
            st.caption(source["text"][:500] + ("…" if len(source["text"]) > 500 else ""))

    with st.expander("🔍 How I found the answer"):
        for name, result in reply["steps"]:
            st.markdown(f"**{name}:** {result}")


# ---------- Sidebar controls for this page ----------
if st.sidebar.button("🗑️ Clear chat"):
    st.session_state.messages = []

# ---------- Chat history ----------
if not st.session_state.messages:
    with st.chat_message("assistant"):
        st.markdown("Welcome to RESTO24! 👋 I'm your virtual waiter. What can I get you today?")

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        if message["role"] == "user":
            st.markdown(message["content"])
        else:
            show_reply(message["content"])

# ---------- New question ----------
question = st.chat_input("Type your question...")

# Example buttons, shown only before the first question
if not st.session_state.messages:
    st.write("Try one of these:")
    cols = st.columns(len(EXAMPLES))
    for col, example in zip(cols, EXAMPLES):
        if col.button(example):
            question = example

if question:
    history = list(st.session_state.messages)  # the conversation BEFORE this question
    st.session_state.messages.append({"role": "user", "content": question})
    # Save the question for the staff dashboard
    get_store()["questions"].append({
        "time": datetime.now().strftime("%H:%M"),
        "customer": st.session_state.get("customer_name", ""),
        "question": question,
    })
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        with st.spinner("The waiter is looking at the menu..."):
            reply = get_waiter_reply(question, history, get_store()["settings"])
        show_reply(reply)

    st.session_state.messages.append({"role": "assistant", "content": reply})
