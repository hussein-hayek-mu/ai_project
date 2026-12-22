"""
RESTO24 - Multi-agent workflow with LangGraph.

The agents share one state (AgentState) and each one fills its part of it:

    classify ──> question ──> RAG retrieval ──> menu answer ─────────────────────────────────────┐
       │                        ^                                                                │
       │                        │ (no dish found)                                                │
       │                        │                                                                v
       └──> order ──> order lookup ──> order total ──> within budget ──> confirm order ──> final format
                                            │                                                    ^
                                            └──> over budget ──> suggest cheaper ────────────────┘

Run it in the terminal:   python multi_agent.py
"""
from langgraph.graph import StateGraph, END
from typing import TypedDict
from langchain.agents import create_agent
from langchain.tools import tool
from langchain_openai import ChatOpenAI
import os
import sys
import json

# The RAG pipeline (the course RAG, step by step) is in ../rag/full_rag.py
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "rag"))
import full_rag  # noqa: E402

# ----------------- Restaurant database (read from the documents) ----------------------
# Same idea as a fixed database: dictionaries we can look up quickly.
DOCUMENTS = full_rag.load_documents()

MENU_PRICES = {
    doc["metadata"]["name"]: doc["metadata"]["price_min"]
    for doc in DOCUMENTS
    if doc["metadata"].get("type") == "menu_item" and doc["metadata"].get("orderable", True)
}

DELIVERY_FEES = {
    doc["metadata"]["zone"]: doc["metadata"]["fee"]
    for doc in DOCUMENTS
    if doc["metadata"].get("type") == "delivery_zone"
}

DISCOUNT_FROM = 5000   # when the dishes reach 5,000 F CFA...
DISCOUNT = 500         # ...the delivery costs 500 F CFA less


# Step 1: ----------------- LLM Declaration ----------------------------
def get_deepseek(think=False):
    """
    returns a model object to invoke DeepSeek (same key as the RAG, in the .env file)
    The OpenRouter model can "think" before it answers. Thinking can use all the tokens,
    so it is off for the simple agents, and on (with more tokens) for the agent that plans.
    """
    llm_model = ChatOpenAI(
        model=full_rag.DEEPSEEK_MODEL,
        api_key=full_rag.DEEPSEEK_API_KEY or "missing-key",
        base_url=full_rag.DEEPSEEK_BASE_URL,
        temperature=0,
        max_tokens=4000 if think else 1000,
        timeout=60 if think else 30,
        extra_body=None if think else full_rag.LLM_EXTRA_BODY,
    )
    return llm_model


# Shared LLM (classify, answer, read the order, confirm)
llm = get_deepseek()
# The "suggest cheaper" agent plans a new order with a tool and checks the total: it thinks first
planner_llm = get_deepseek(think=True)


# Step 2: -------------------- State Definition ---------------------
class AgentState(TypedDict):
    query: str
    history: str | None          # the previous exchange, so "ok, take that one" makes sense
    classification: str | None
    chunks: list | None          # chunks found by the RAG
    dishes: list | None          # [{"name": ..., "qty": ..., "price": ...}]
    zone: str | None
    budget: int | None
    items_total: int | None
    delivery_fee: int | None
    total: int | None
    assessment: str | None       # "within_budget" or "over_budget"
    message: str | None
    final_answer: str | None


# Step 3: --------------------- Create Graph Nodes --------------------
# Node 1: @@@@@ Classify the customer message @@@@@
def classify_question(state: AgentState):
    prompt = f"""
    Classify this restaurant customer message strictly as either:
    - 'order': the customer wants dishes, accepts or changes a suggested order,
      or asks how much an order will cost
    - 'question': any other question (menu, ingredients, prices, delivery, opening hours...)
    Previous exchange: {state.get('history') or 'none'}
    Message: {state['query']}
    Answer with ONLY the label.
    """
    label = llm.invoke(prompt).content.strip().lower()
    return {"classification": label}


# Node 2: @@@@@ Question - RAG Retrieval Agent @@@@@
def rag_retrieval(state: AgentState):
    collection = full_rag.get_collection()
    chunks = full_rag.search(state["query"], collection)
    return {"chunks": chunks}


# Node 3: @@@@@ Question - Menu Answer Agent @@@@@
def menu_answer(state: AgentState):
    context = "\n\n".join(f"({c['metadata']['source']})\n{c['text']}" for c in state["chunks"])
    prompt = f"""
    You are the waiter of RESTO24, a restaurant in Abidjan. Answer the customer in English,
    in a few short sentences, using ONLY the information below (it is written in French).
    Give prices in F CFA. If the answer is not in the information, say so and suggest
    calling the restaurant on +225 07 77 77 70 15.
    If the customer wants to order but did not say exactly which dish (e.g. "a burger"),
    list the matching dishes with their price and ask which one they want.

    Information:
    {context}

    Previous exchange: {state.get('history') or 'none'}
    Customer: {state['query']}
    """
    text = llm.invoke(prompt).content
    sources = sorted({c["metadata"]["source"] for c in state["chunks"]})
    return {"message": text + "\n\n*Sources: " + ", ".join(sources) + "*"}


# Node 4: %%%% Order - Lookup Agent: the LLM reads the order, Python checks it %%%%
def order_lookup(state: AgentState):
    prompt = f"""
    You take orders for the RESTO24 restaurant. Write the customer's order as JSON.
    - Use ONLY dish names from the menu list, written exactly as in the list.
      Match English, plural or misspelled words to the closest dish
      (e.g. "two pizzas royale" -> 2 x "Pizza Royale", "chicken shawarma" -> "Shawarma Poulet").
    - If the customer accepts or changes the order from the previous exchange, use those dishes.
    - If it is not clear which dish they mean (e.g. "a burger"), do NOT guess: leave it out.
    - zone: one name from the zone list, or null.
    Answer with ONLY the JSON, like: {{"dishes": [{{"name": "Pizza Royale", "qty": 2}}], "zone": "Vallon"}}

    Menu: {"; ".join(MENU_PRICES)}
    Zones: {"; ".join(DELIVERY_FEES)}
    Previous exchange: {state.get('history') or 'none'}
    New message: {state['query']}
    """
    try:
        text = llm.invoke(prompt).content
        order = json.loads(text[text.index("{"):text.rindex("}") + 1])
    except Exception:
        order = {}  # the LLM did not answer or did not write JSON -> no dish found

    # Python checks every name: the LLM can't invent a dish or a price
    dishes = []
    for item in order.get("dishes") or []:
        name = item.get("name")
        if name in MENU_PRICES:
            try:
                qty = max(1, min(int(item.get("qty") or 1), 50))
            except (TypeError, ValueError):
                qty = 1  # the LLM wrote something that is not a number
            dishes.append({"name": name, "qty": qty, "price": MENU_PRICES[name]})
    zone = order.get("zone") if order.get("zone") in DELIVERY_FEES else None

    budget = full_rag.find_budget(state["query"]) or full_rag.find_budget(state.get("history") or "")
    return {"dishes": dishes, "zone": zone, "budget": budget}


# Node 5: %%%% Order - Compute the total (Python, so the math is always right) %%%%
def order_total(state: AgentState):
    items_total = sum([d["price"] * d["qty"] for d in state["dishes"]])

    fee = 0
    if state["zone"]:
        fee = DELIVERY_FEES[state["zone"]]
        if items_total >= DISCOUNT_FROM:
            fee -= DISCOUNT

    total = items_total + fee
    budget = state["budget"]
    assessment = "over_budget" if budget and total > budget else "within_budget"
    return {"items_total": items_total, "delivery_fee": fee, "total": total, "assessment": assessment}


@tool
def get_dishes_under(max_price: int) -> str:
    """Get the menu dishes that cost max_price F CFA or less, most expensive first."""
    dishes = [f"{name}: {price} F CFA"
              for name, price in sorted(MENU_PRICES.items(), key=lambda x: x[1], reverse=True)
              if price <= max_price]
    print("Dishes under", max_price, ":", len(dishes))  ################ Debug
    return "\n".join(dishes[:20]) or "No dish at this price."


# Node 6: %%%% Order - Over budget: suggest cheaper dishes %%%%
def suggest_cheaper(state: AgentState):
    prompt = f"""
    You are an assistant agent of the RESTO24 restaurant. The customer's order is over budget.
    Use the tool to find dishes the customer can afford, then suggest ONE new order
    (2 or 3 dishes) that fits in the budget, close to what the customer wanted.
    Remember the delivery fee is {state['delivery_fee']} F CFA.
    Check your total before answering and write only the final suggestion:
    a short list with the price of each dish, then the new total. Be short and friendly.
    """
    agent = create_agent(
        model=planner_llm,
        tools=[get_dishes_under],
        system_prompt=prompt
    )
    wanted = ", ".join([f"{d['qty']} x {d['name']}" for d in state["dishes"]])
    result = agent.invoke(
        {
            "messages": f"The customer wants {wanted}. This costs {state['total']} F CFA with delivery, "
                        f"but the budget is {state['budget']} F CFA. Suggest a cheaper order."
        }
    )
    text = result["messages"][-1].content
    message = (f"**Your order costs {state['total']:,} F CFA, which is over your budget of "
               f"{state['budget']:,} F CFA. Here is a cheaper idea:**\n\n")
    return {"message": message + text}


# Node 7: %%%% Order - Within budget: confirm the order %%%%
def confirm_order(state: AgentState):
    lines = "\n".join([f"- {d['qty']} x {d['name']}: {d['price'] * d['qty']:,} F CFA" for d in state["dishes"]])
    delivery = f"Delivery to {state['zone']}: {state['delivery_fee']:,} F CFA" if state["zone"] else "Pickup at the restaurant (no delivery fee)"
    prompt = f"""
    Write ONE short friendly sentence (in English) to tell the customer their RESTO24 order looks good,
    and suggest one drink or dessert that goes well with it. Do not write any price.
    The order: {lines}
    """
    text = llm.invoke(prompt).content
    summary = f"{lines}\n- {delivery}\n\n**Total: {state['total']:,} F CFA** (cash only)"
    return {"message": summary + "\n\n" + text}


# Node 8: &&&& Final Formatting Node &&&&
def format_response(state: AgentState):
    message = full_rag.add_dollars(state["message"])  # 4,500 F CFA -> 4,500 F CFA (≈ $7.50)
    formatted = f"""**QUERY:** {state['query']}

**RESULT:**

{message}
"""
    return {"message": message, "final_answer": formatted}


# Step 4: --------- Build the Graph ---------------------
graph = StateGraph(AgentState)

# Step 5: ---------------- Add nodes ----------------------
graph.add_node("node_classify", classify_question)
graph.add_node("node_rag_retrieval", rag_retrieval)
graph.add_node("node_menu_answer", menu_answer)
graph.add_node("node_order_lookup", order_lookup)
graph.add_node("node_order_total", order_total)
graph.add_node("node_suggest_cheaper", suggest_cheaper)
graph.add_node("node_confirm_order", confirm_order)
graph.add_node("node_final_format", format_response)

# Step 6: ------------------- Set Entry point ----------------------------
graph.set_entry_point("node_classify")


# Step 7: -------------------- Create Edges to link Nodes ---------------------
# Conditional routing based on classification
def route(state: AgentState):
    # the LLM sometimes adds quotes or a dot, so we only check the word
    return "order" if "order" in state["classification"] else "question"


graph.add_conditional_edges(
    "node_classify",
    route,
    {
        "question": "node_rag_retrieval",
        "order": "node_order_lookup",
    }
)

# Question chain
graph.add_edge("node_rag_retrieval", "node_menu_answer")
graph.add_edge("node_menu_answer", "node_final_format")


# Order chain: if no dish was found, the order agent hands the message to the RAG agent
def route2(state: AgentState):
    return "found" if state["dishes"] else "not_found"


graph.add_conditional_edges(
    "node_order_lookup",
    route2,
    {
        "found": "node_order_total",
        "not_found": "node_rag_retrieval",
    }
)


def route3(state: AgentState):
    return state["assessment"]


graph.add_conditional_edges(
    "node_order_total",
    route3,
    {
        "within_budget": "node_confirm_order",
        "over_budget": "node_suggest_cheaper",
    }
)

graph.add_edge("node_confirm_order", "node_final_format")
graph.add_edge("node_suggest_cheaper", "node_final_format")

# Step 8: ------------- Set End Node ---------------------
graph.add_edge("node_final_format", END)

# Step 9: ------------- Compile Graph ---------------------
app = graph.compile()

# Step 10: ----------------- Run Examples -----------------------------
if __name__ == "__main__":
    examples = [
        "Do you deliver to Vallon? How much is it?",                         # question -> RAG
        "I want 2 Cheese Burger and 1 Jus d'orange delivered to Palmeraie",  # order within budget
        "2 Pizza Royale and a Banana Split to Riviera 3, budget 15000",      # order over budget
    ]
    for i, query in enumerate(examples, 1):
        print("#" * 30)
        result = app.invoke({"query": query})
        print(f"\n=== RESPONSE {i} ===")
        print(result["final_answer"])
