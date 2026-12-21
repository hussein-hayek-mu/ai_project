import streamlit as st
import pandas as pd
import backend
from backend import full_rag

st.title("🤖 Multi-Agent Assistant")
st.write("Several agents work together with **LangGraph**. They all read and write the same "
         "shared state, and the graph sends the message to the right agent at each step.")

if not full_rag.DEEPSEEK_API_KEY:
    st.error("No DEEPSEEK_API_KEY in the .env file: the agents cannot call the LLM.")
    st.stop()

agents = backend.load_agents()

# Who does what (node name in the graph -> agent)
AGENTS = {
    "node_classify": {"name": "Classifier Agent", "role": "Decides if the message is a question or an order", "uses": "LLM"},
    "node_rag_retrieval": {"name": "RAG Retrieval Agent", "role": "Finds the right chunks in the vector database", "uses": "RAG (ChromaDB)"},
    "node_menu_answer": {"name": "Menu Answer Agent", "role": "Writes the answer from the retrieved chunks", "uses": "LLM"},
    "node_order_lookup": {"name": "Order Lookup Agent", "role": "Finds the dishes, quantities, zone and budget in the message", "uses": "Python"},
    "node_order_total": {"name": "Cashier Agent", "role": "Computes items + delivery fee, checks the budget", "uses": "Python"},
    "node_suggest_cheaper": {"name": "Budget Advisor Agent", "role": "Over budget: finds cheaper dishes with a tool", "uses": "LLM + tool"},
    "node_confirm_order": {"name": "Order Confirmation Agent", "role": "Within budget: writes the order summary", "uses": "LLM"},
    "node_final_format": {"name": "Response Agent", "role": "Formats the final answer", "uses": "Python"},
}


def draw_graph(visited):
    """The graph in Graphviz format. The agents that ran are coloured."""
    lines = ["digraph {", "rankdir=LR;",
             'node [shape=box, style="rounded,filled", fillcolor="white", fontname="Arial"];']
    for edge in agents.app.get_graph().edges:
        style = "dashed" if edge.conditional else "solid"
        lines.append(f'"{edge.source}" -> "{edge.target}" [style={style}];')
    for node, info in AGENTS.items():
        color = "#F4C7B8" if node in visited else "white"
        lines.append(f'"{node}" [label="{info["name"]}", fillcolor="{color}"];')
    lines.append("}")
    return "\n".join(lines)


def path_name(visited):
    """A short name for the path the message took (used on the Home dashboard)."""
    if "node_suggest_cheaper" in visited:
        return "order over budget"
    if "node_confirm_order" in visited:
        return "order within budget"
    if "node_order_lookup" in visited:
        return "order → sent to RAG"
    return "question"


# ---------- The team ----------
with st.expander("👥 The agents and their job", expanded=True):
    st.dataframe(pd.DataFrame(AGENTS.values()), hide_index=True)

# ---------- Ask ----------
EXAMPLES = [
    "Do you deliver to Vallon? How much is it?",
    "I want 2 Cheese Burger and 1 Jus d'orange delivered to Palmeraie",
    "2 Pizza Royale and a Banana Split to Riviera 3, budget 15000",
    "I'd like to order something with chicken",
]
example = st.selectbox("Pick an example or write your own message below", ["—"] + EXAMPLES)
query = st.text_area("Customer message", value="" if example == "—" else example, height=80)

if st.button("▶️ Run the agents", type="primary", disabled=not query.strip()):
    state = {"query": query}
    visited = []
    steps = []
    with st.status("The agents are working...", expanded=True) as status:
        # stream() gives us the output of each agent as soon as it finishes
        for update in agents.app.stream({"query": query}, stream_mode="updates"):
            for node, output in update.items():
                state.update(output)
                visited.append(node)
                steps.append((node, output))
                st.write(f"✅ **{AGENTS[node]['name']}** done")
        status.update(label="All agents finished", state="complete", expanded=False)

    st.session_state.agent_result = {"state": state, "visited": visited, "steps": steps}
    st.session_state.agent_history.append({"query": query, "route": path_name(visited)})

# ---------- Results (kept on screen until the next run) ----------
result = st.session_state.get("agent_result")

left, right = st.columns([3, 2])
with left:
    st.subheader("Workflow graph")
    st.graphviz_chart(draw_graph(result["visited"] if result else []))
    st.caption("Dashed arrows = the graph chooses one path. Coloured boxes = the agents that ran.")

with right:
    st.subheader("Final answer")
    if result:
        with st.container(border=True):
            st.markdown(result["state"]["final_answer"])
    else:
        st.info("Run the agents to see the answer here.")

if result:
    st.subheader("What each agent did")
    for i, (node, output) in enumerate(result["steps"], 1):
        info = AGENTS[node]
        with st.expander(f"{i}. {info['name']} · {info['uses']}"):
            st.caption(info["role"])
            if "chunks" in output:
                st.dataframe(pd.DataFrame([{"chunk": c["id"], "similarity": c["similarity"]}
                                           for c in output["chunks"]]), hide_index=True)
            else:
                st.json(output)

    with st.expander("🗂️ The shared state at the end"):
        shared = dict(result["state"])
        if shared.get("chunks"):
            shared["chunks"] = [c["id"] for c in shared["chunks"]]  # ids only, the texts are long
        st.json(shared)
