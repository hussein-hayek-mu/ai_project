# Page "Order Assistant" (customers): a chat with the team of AI agents (multi_agent.py).
# Each answer shows what every agent did, and a checked order can be sent to the kitchen.
import time
import streamlit as st
import pandas as pd
import backend
from backend import full_rag
from store import add_order, log_question
from customer import sign_in_form

# Node name in the LangGraph graph -> the agent behind it
AGENTS = {
    "node_classify": ("🧭 Classifier Agent", "decides if the message is a question or an order"),
    "node_rag_retrieval": ("🔎 RAG Retrieval Agent", "finds the right chunks in the vector database"),
    "node_menu_answer": ("📖 Menu Answer Agent", "writes the answer from the chunks"),
    "node_order_lookup": ("📝 Order Lookup Agent", "reads the order; Python checks every dish against the menu"),
    "node_order_total": ("🧮 Cashier Agent", "computes items + delivery fee and checks the budget"),
    "node_suggest_cheaper": ("💰 Budget Advisor Agent", "over budget: finds cheaper dishes with a tool"),
    "node_confirm_order": ("✅ Order Confirmation Agent", "within budget: writes the order summary"),
    "node_final_format": ("🧑‍💼 Response Agent", "adds the dollar prices and formats the answer"),
}
EXAMPLES = [
    "Do you deliver to Vallon?",
    "Two cheese burgers and an orange juice to Palmeraie",
    "2 pizzas royale and a banana split to Riviera 3, budget 15000",
]
SORRY = "😕 Sorry, the agents can't reach the AI right now. Please try again in a moment."


def get_agents_reply(question):
    """The agents work on the message, one after the other, sharing one state."""
    messages = st.session_state.agent_messages
    # The previous exchange, so the agents understand "ok, take that one" or "add a Coca"
    history = ""
    if len(messages) >= 2:
        history = f"Customer: {messages[-2]['content']}\nAssistant: {messages[-1]['content']}"

    start = time.time()
    state = {"query": question, "history": history}
    steps = []
    try:
        for update in backend.load_agents().app.stream(state, stream_mode="updates"):
            for node, output in update.items():
                state.update(output)
                steps.append({"node": node, "output": what_it_did(output)})
    except Exception:
        return {"role": "assistant", "content": SORRY, "id": len(messages) + 2}  # internet or API problem

    reply = {"role": "assistant", "content": state["message"], "steps": steps,
             "seconds": round(time.time() - start, 1), "id": len(messages) + 2}
    if state.get("assessment") == "within_budget":  # a checked order the customer can send
        reply["order"] = {"dishes": state["dishes"], "zone": state["zone"], "delivery_fee": state["delivery_fee"]}
    if state.get("assessment") == "over_budget":    # the Budget Advisor made a suggestion
        reply["suggestion"] = True
    return reply


def what_it_did(output):
    """The values an agent wrote in the shared state (chunk ids only, the texts are long)."""
    shown = {}
    for key, value in output.items():
        if key == "chunks":
            shown[key] = [c["id"] for c in value]
        elif key != "final_answer":
            shown[key] = value
    return shown


def path_name(visited):
    """A short name for the path the message took in the graph (for the staff dashboard)."""
    if "node_suggest_cheaper" in visited:
        return "order over budget"
    if "node_confirm_order" in visited:
        return "order within budget"
    if "node_order_lookup" in visited:
        return "order → sent to RAG"
    return "question"


def send_to_kitchen(msg):
    """The order the agents checked goes to the Kitchen page, like an order from the menu."""
    order = msg["order"]
    zone = order["zone"] or "Pickup at the restaurant"
    msg["order_id"] = add_order(order["dishes"], zone, order["delivery_fee"], "", "Order Assistant")
    st.session_state.celebrate = True


def send_or_ask(msg):
    """Send the order, or first ask who is ordering (a small form opens under the answer)."""
    if st.session_state.customer:
        send_to_kitchen(msg)
    else:
        st.session_state.pending_send = msg["id"]


def take_suggestion():
    st.session_state.next_question = "OK, I take your suggestion"


def show_reply(reply, is_last):
    st.markdown(reply["content"])
    if "steps" not in reply:
        return  # the "sorry" message has no agents

    if reply.get("order_id"):
        st.success(f"✅ Sent to the kitchen as order #{reply['order_id']}. Follow it on the Home page.")
    elif reply.get("order"):
        if not reply["order"]["zone"]:
            st.caption("📍 No delivery zone in your message, so this is a pickup order. "
                       "Write your zone (e.g. “to Vallon”) to get it delivered.")
        st.button("🧑‍🍳 Send to kitchen", key=f"send_{reply['id']}", type="primary",
                  on_click=send_or_ask, args=(reply,))
        # The customer clicked "Send" before signing in: ask who is ordering, then send
        if st.session_state.pending_send == reply["id"] and st.session_state.customer is None:
            sign_in_form("agents", then=send_to_kitchen, args=(reply,))
    if reply.get("suggestion") and is_last:
        st.button("✅ Take this suggestion", key=f"take_{reply['id']}", on_click=take_suggestion)

    with st.expander(f"🤖 What each agent did ({len(reply['steps'])} agents · {reply['seconds']} s)"):
        st.markdown("**Path:** " + " → ".join([AGENTS[s["node"]][0] for s in reply["steps"]]))
        for step in reply["steps"]:
            name, role = AGENTS[step["node"]]
            st.markdown(f"**{name}:** {role}")
            st.json(step["output"], expanded=False)
        visited = [s["node"] for s in reply["steps"]]
        st.dataframe(pd.DataFrame([{"agent": name, "job": role, "worked": "✅" if node in visited else ""}
                                   for node, (name, role) in AGENTS.items()]), hide_index=True)


def show_chat():
    """The chat: the history, then the box to write a new message."""
    if st.session_state.celebrate:
        st.balloons()
        st.session_state.celebrate = False

    # ---------- Chat history ----------
    messages = st.session_state.agent_messages
    for message in messages:
        with st.chat_message(message["role"]):
            if message["role"] == "user":
                st.markdown(message["content"])
            else:
                show_reply(message, message is messages[-1])

    # ---------- New message ----------
    # typed by the customer, or "OK, I take your suggestion" after a click on that button
    question = st.chat_input("Ask or order...") or st.session_state.pop("next_question", None)

    # Example buttons, shown only before the first message
    if not messages:
        st.write("Try one of these:")
        cols = st.columns(len(EXAMPLES))
        for col, example in zip(cols, EXAMPLES):
            if col.button(example, width="stretch"):
                question = example

    if question:
        with st.chat_message("user"):
            st.markdown(question)

        with st.chat_message("assistant"):
            with st.spinner("The agents are working..."):
                reply = get_agents_reply(question)

        messages.append({"role": "user", "content": question})
        messages.append(reply)
        if "steps" in reply:
            log_question("Order Assistant", question, path_name([s["node"] for s in reply["steps"]]))
        st.rerun()  # show the answer from the history, with its buttons


# ---------- Page ----------
st.title("🛎️ Order Assistant")
st.write("Write your order in your own words (even with a budget), or ask a question. "
         "A team of AI agents (LangGraph) works on it together.")

if st.sidebar.button("🗑️ Clear chat"):
    st.session_state.agent_messages = []
    st.session_state.pending_send = None

if full_rag.DEEPSEEK_API_KEY:
    show_chat()
else:
    st.error("No DEEPSEEK_API_KEY in the .env file: the agents cannot call the LLM.")
