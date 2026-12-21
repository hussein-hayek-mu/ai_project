# The restaurant menu, read from the same documents the RAG uses (documents/items/*.md)
import re
import streamlit as st
from backend import full_rag

RESTAURANT_NAME = "RESTO24"
PHONE = "+225 07 77 77 70 15"

# The documents are in French: English names for the categories
CATEGORY_NAMES = {
    "Burger & Snacks": "Burgers & Snacks",
    "Salades, Pizza & Plats": "Salads, Pizza & Main Dishes",
    "Rafraichissants & Desserts": "Drinks & Desserts",
    "Petit Déjeuner": "Breakfast",
}


class Dish:
    """One dish of the menu."""

    def __init__(self, name, category, section, price, max_price, description, tags):
        self.name = name
        self.category = category
        self.section = section
        self.price = price
        self.max_price = max_price
        self.description = description
        self.tags = tags

    def price_text(self):
        """4500 -> '4,500 F CFA', or a range when the dish has several sizes."""
        if self.max_price > self.price:
            return f"{self.price:,} – {self.max_price:,} F CFA"
        return f"{self.price:,} F CFA"

    def to_dict(self):
        return {"Dish": self.name, "Category": self.category, "Section": self.section,
                "Price (F CFA)": self.price, "Description": self.description}


def find_description(text):
    """The text under the '## Description' heading of an item document."""
    match = re.search(r"## Description[^\n]*\n(.+?)(?:\n## |\Z)", text, re.S)
    description = match.group(1).strip() if match else ""
    return "" if description.startswith("Le menu ne donne pas") else description


@st.cache_data
def load_menu_rows():
    """Read the item documents once. Returns plain dicts (easy to cache)."""
    rows = []
    for doc in full_rag.load_documents():
        meta = doc["metadata"]
        if meta.get("type") != "menu_item":
            continue
        rows.append({
            "name": meta["name"],
            "category": CATEGORY_NAMES.get(meta["tab"], meta["tab"]),
            "section": meta["section"],
            "price": meta["price_min"],
            "max_price": meta.get("price_max", meta["price_min"]),
            "description": find_description(doc["text"]),
            "tags": meta.get("tags", []),
        })
    return rows


MENU = [Dish(**row) for row in load_menu_rows()]
CATEGORIES = list(CATEGORY_NAMES.values())
