# Shared data for ALL users (every customer and every staff member).
#
# st.session_state is private to one browser tab, so an order placed on a
# customer's phone would never reach the kitchen screen. This module is imported
# only once by the server, so STORE is the same dictionary for everybody.
# Orders and messages are also saved in data.json, so a restart does not lose them.
import os
import json
import threading
from datetime import datetime
import streamlit as st
from backend import full_rag

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data.json")


def load():
    saved = {"orders": [], "questions": []}
    try:
        with open(DATA_FILE, encoding="utf-8") as f:
            saved = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        pass  # first start, or a damaged file: start with empty lists
    return {
        "orders": saved["orders"],        # placed orders (the kitchen sees these)
        "questions": saved["questions"],  # messages customers sent to the two chats
        "settings": {"temperature": full_rag.TEMPERATURE, "top_k": full_rag.TOP_K},
    }


STORE = load()
LOCK = threading.Lock()  # two customers ordering at the same second get different numbers


def save():
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump({"orders": STORE["orders"], "questions": STORE["questions"]}, f, ensure_ascii=False, indent=1)


def add_order(items, zone, fee, notes, source):
    """Send an order to the kitchen. Returns its number."""
    customer = st.session_state.customer
    orders = STORE["orders"]
    items_total = sum([item["price"] * item["qty"] for item in items])
    with LOCK:
        orders.append({
            "id": len(orders) + 1,
            "customer": customer["name"],
            "phone": customer["phone"],  # the phone number tells one customer from another
            "zone": zone,
            "items": items,
            "notes": notes,
            "items_total": items_total,
            "delivery_fee": fee,
            "total": items_total + fee,
            "source": source,  # "Menu" or "Order Assistant"
            "time": datetime.now().strftime("%d/%m %H:%M"),
            "status": "New",
        })
        save()
        return len(orders)


def set_status(order, status):
    order["status"] = status
    save()


def log_question(chat, question, path=""):
    """Keep what customers ask, for the staff dashboard."""
    customer = st.session_state.customer
    STORE["questions"].append({
        "time": datetime.now().strftime("%d/%m %H:%M"),
        "customer": customer["name"] if customer else "Guest",
        "phone": customer["phone"] if customer else "",  # the phone number tells one customer from another
        "chat": chat,
        "question": question,
        "agents path": path,
    })
    save()
