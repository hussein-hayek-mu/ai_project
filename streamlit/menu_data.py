# The restaurant menu, read from the same documents the RAG uses (documents/items/*.md)
import re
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
CATEGORY_EMOJI = {"Burgers & Snacks": "🍔", "Salads, Pizza & Main Dishes": "🍕",
                  "Drinks & Desserts": "🥤", "Breakfast": "🍳"}

# One emoji per menu section, to give the cards some life
SECTION_EMOJI = {
    "Burgers": "🍔", "Pizza": "🍕", "Pâtes": "🍝", "Salades": "🥗", "Entrées": "🥟",
    "Plats Principaux": "🍛", "Nos spécialités (plats grillés)": "🍢", "Nos Assiettes": "🍽️",
    "Sandwichs, Shawarmas & Quesadillas": "🌯", "Manaïch (manakish libanais)": "🫓",
    "Nos croques": "🥪", "Spécialités (formules à partager)": "🥘", "Desserts": "🍰",
    "Glaces": "🍨", "Nos Yaourts": "🥣", "Boissons chaudes": "☕", "Freshers": "🧃",
    "Jus Naturel": "🍊", "Smoothies": "🥤", "Sodas": "🥫", "Nos frappés": "🧋",
    "Chicha": "💨", "Œufs": "🍳", "Formules petit-déjeuner": "🥐",
}

# The ingredient tags are in French: an English badge for each one
TAG_LABELS = {"bœuf / viande": "🥩 beef", "fromage": "🧀 cheese", "poulet": "🍗 chicken",
              "café": "☕ coffee", "fruits": "🍓 fruit", "œuf": "🥚 egg", "chocolat": "🍫 chocolate",
              "champignons": "🍄 mushrooms", "frites": "🍟 fries"}


def money(amount):
    """4500 -> '4,500 F CFA (≈ $7.50)'"""
    return f"{amount:,} F CFA (≈ ${amount / full_rag.USD_RATE:,.2f})"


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
        """'4,500 F CFA (≈ $7.50)', or 'from ...' when the dish has several sizes."""
        if self.max_price > self.price:
            return "from " + money(self.price)
        return money(self.price)

    def emoji(self):
        return SECTION_EMOJI.get(self.section, "🍽️")

    def badges(self):
        """The tags as small coloured badges (Streamlit markdown): ':orange-badge[🧀 cheese]'"""
        return " ".join([f":orange-badge[{TAG_LABELS.get(tag, tag)}]" for tag in self.tags])

    def to_dict(self):
        return {"Dish": self.name, "Category": self.category, "Section": self.section,
                "Price (F CFA)": self.price, "Description": self.description}


def find_description(text):
    """The text under the '## Description' heading of an item document."""
    match = re.search(r"## Description[^\n]*\n(.+?)(?:\n## |\Z)", text, re.S)
    description = match.group(1).strip() if match else ""
    return "" if description.startswith("Le menu ne donne pas") else description


# Read the documents folder once, when the app starts (the same files the RAG uses)
DOCUMENTS = full_rag.load_documents()


def load_menu_rows():
    """One plain dict per dish, from the item documents."""
    rows = []
    for doc in DOCUMENTS:
        meta = doc["metadata"]
        if meta.get("type") != "menu_item" or not meta.get("orderable", True):
            continue  # only the dishes a customer can order (same list as the agents)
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

# ---------- Delivery ----------
PICKUP = "Pickup at the restaurant"
DELIVERY_FEES = {doc["metadata"]["zone"]: doc["metadata"]["fee"]
                 for doc in DOCUMENTS if doc["metadata"].get("type") == "delivery_zone"}
ZONES = [PICKUP] + sorted(DELIVERY_FEES)
DISCOUNT_FROM = 5000   # when the dishes reach 5,000 F CFA...
DISCOUNT = 500         # ...the delivery costs 500 F CFA less


def delivery_fee(zone, items_total):
    if zone not in DELIVERY_FEES:
        return 0  # pickup
    fee = DELIVERY_FEES[zone]
    return fee - DISCOUNT if items_total >= DISCOUNT_FROM else fee
