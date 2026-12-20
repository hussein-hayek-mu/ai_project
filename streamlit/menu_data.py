# Restaurant menu, read from the SAME documents the AI waiter uses (documents/items/*.md).
#
# Before, this file was a hand-typed demo menu ("Cedar Table", prices in $). Now the menu
# page and the AI waiter can never disagree: both come from one source. When the
# documents are regenerated with new prices, restarting the app updates the menu.
#
# Each dish is a dictionary:
#   name, tab, tab_en, section, description, aliases, orderable, note,
#   price      -> the lowest price (used for sorting / filters)
#   variants   -> [{"label": "Burger", "price": 4500}, {"label": "Combo", "price": 5500}]
#   options    -> [{"group": "Accompagnement", "group_en": "Side", "required": True,
#                   "max": 1, "choices": [{"name": "Riz", "extra": 0}, ...]}]

import os
import re
from rag_bridge import full_rag

RESTAURANT_NAME = "RESTO24"
CURRENCY = "F CFA"
PHONE = "+225 07 77 77 70 15"

# Customer phone numbers: Côte d'Ivoire code + 10 digits, e.g. +225 07 12 34 56 78
PHONE_PREFIX = "+225"
PHONE_DIGITS = 10

# Delivery rule (documents/general/delivery-zones.md): 500 F CFA less when the items reach 5 000 F CFA
DELIVERY_DISCOUNT = 500
DELIVERY_DISCOUNT_FROM = 5000

ITEMS_FOLDER = os.path.join(full_rag.DOCUMENTS_FOLDER, "items")
ZONES_FOLDER = os.path.join(full_rag.DOCUMENTS_FOLDER, "zones")

# The documents are in French: English labels for the interface.
TAB_LABELS = {
    "Burger & Snacks": "Burgers & Snacks",
    "Salades, Pizza & Plats": "Salads, Pizza & Main Dishes",
    "Rafraichissants & Desserts": "Drinks & Desserts",
    "Petit Déjeuner": "Breakfast",
}
OPTION_LABELS = {
    "Accompagnement": "Side", "Parfum": "Flavour", "Supplément": "Extra",
    "Croissant": "Croissant", "Choix d'oeuf": "Egg", "Viande": "Meat",
    "Jus naturel": "Fresh juice", "Jambon": "Ham", "Fromage": "Cheese",
    "Boisson": "Drink", "Boisson chaude": "Hot drink", "Avec poulet": "With chicken",
}

NUMBER = r"[\d\s \xa0]+"
PRICE_LINE_RE = re.compile(rf"^- (?:(.+?) : )?({NUMBER}) F CFA$")
OPTION_LINE_RE = re.compile(r"^- \*\*(.+?)\*\* \((.+?)\) : (.+?)\.?$")
CHOICE_RE = re.compile(rf"([^,]+?) \((sans supplément|\+{NUMBER}F CFA)\)")


def to_int(text):
    return int(re.sub(r"\D", "", text))


def format_price(amount):
    """4500 -> '4,500 F CFA'"""
    return f"{amount:,.0f} {CURRENCY}"


def split_sections(body):
    """'## Prix\n...' -> {'Prix': '...'}"""
    sections = {}
    for part in re.split(r"\n(?=## )", body):
        if part.startswith("## "):
            title, _, content = part[3:].partition("\n")
            sections[title.strip()] = content.strip()
        else:
            sections["_intro"] = part
    return sections


def parse_item(path):
    with open(path, encoding="utf-8") as f:
        meta, body = full_rag.parse_front_matter(f.read())
    if meta.get("type") != "menu_item":
        return None
    sections = split_sections(body)

    # Description (empty when the menu has none)
    description = next((v for k, v in sections.items() if k.startswith("Description")), "")
    if description.startswith("Le menu ne donne pas"):
        description = ""

    # Prices: "- 5 500 F CFA" or "- Combo : 5 500 F CFA"; other lines are notes
    variants, notes = [], []
    for line in sections.get("Prix", "").splitlines():
        match = PRICE_LINE_RE.match(line.strip())
        if match:
            variants.append({"label": (match.group(1) or "").strip(), "price": to_int(match.group(2))})
        elif line.startswith("- Note de la carte"):
            notes.append(line[2:].strip())
    if not variants:
        variants = [{"label": "", "price": meta.get("price_min", 0)}]

    # Options: "- **Parfum** (choix obligatoire, 1 seul choix) : Vanille (sans supplément), Oreo (+500 F CFA)."
    options = []
    for line in sections.get("Options à choisir", "").splitlines():
        match = OPTION_LINE_RE.match(line.strip())
        if not match:
            continue
        group, rules, choices_text = match.groups()
        numbers = re.findall(r"\d+", rules)
        choices = [{"name": n.strip(), "extra": 0 if e == "sans supplément" else to_int(e)}
                   for n, e in CHOICE_RE.findall(choices_text)]
        options.append({
            "group": group,
            "group_en": OPTION_LABELS.get(group, group),
            "required": "obligatoire" in rules,
            "max": int(numbers[0]) if numbers else 1,
            "choices": choices,
        })

    alias_match = re.search(r"Aussi appelé : (.+?)\.?$", sections.get("_intro", ""), re.M)
    return {
        "id": meta.get("id"),
        "name": meta.get("name", ""),
        "tab": meta.get("tab", ""),
        "tab_en": TAB_LABELS.get(meta.get("tab", ""), meta.get("tab", "")),
        "section": meta.get("section", ""),
        "description": description,
        "aliases": alias_match.group(1) if alias_match else "",
        "orderable": bool(meta.get("orderable", True)),
        "note": " ".join(notes),
        "price": min(v["price"] for v in variants),
        "variants": variants,
        "options": options,
    }


def load_menu():
    menu = []
    for root, _, files in os.walk(ITEMS_FOLDER):
        for name in sorted(files):
            if name.endswith(".md"):
                item = parse_item(os.path.join(root, name))
                if item:
                    menu.append(item)
    tab_order = list(TAB_LABELS)
    menu.sort(key=lambda d: (tab_order.index(d["tab"]) if d["tab"] in tab_order else 99,
                             d["section"], d["price"]))
    return menu


MENU = load_menu()
CATEGORIES = [TAB_LABELS[t] for t in TAB_LABELS if any(d["tab"] == t for d in MENU)]


# ---------- Delivery zones (documents/zones/*.md: one neighbourhood + its fee each) ----------
def load_zones():
    zones = []
    for name in sorted(os.listdir(ZONES_FOLDER)):
        if name.endswith(".md"):
            with open(os.path.join(ZONES_FOLDER, name), encoding="utf-8") as f:
                meta, _ = full_rag.parse_front_matter(f.read())
            if meta.get("type") == "delivery_zone":
                zones.append({"name": meta["zone"], "fee": int(meta["fee"])})
    return sorted(zones, key=lambda z: (z["fee"], z["name"]))


ZONES = load_zones()


def delivery_fee(zone_name, items_total):
    """Fee of the neighbourhood, minus 500 F CFA when the items reach 5 000 F CFA."""
    zone = next((z for z in ZONES if z["name"] == zone_name), None)
    if zone is None:
        return 0
    if items_total >= DELIVERY_DISCOUNT_FROM:
        return zone["fee"] - DELIVERY_DISCOUNT
    return zone["fee"]


def clean_phone(phone):
    """'+225 07 12-34 56 78' -> '+2250712345678' (spaces, dashes and dots removed)."""
    return re.sub(r"[\s.\-]", "", phone or "")


def is_valid_phone(phone):
    """True for PHONE_PREFIX followed by exactly PHONE_DIGITS digits."""
    return re.fullmatch(re.escape(PHONE_PREFIX) + r"\d{" + str(PHONE_DIGITS) + "}", clean_phone(phone)) is not None
