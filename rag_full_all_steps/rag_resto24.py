"""
RESTO24 - what our restaurant adds to the course RAG (rag_step_1 ... rag_step_8):
    - the settings (folders, chunk size, DeepSeek key from the .env file)
    - the '---' header of our .md files, read as metadata (type, price, zone...)
    - the budget in a question ("a pizza under 7000" -> 7000)
    - the dollar price after every F CFA price
    - the waiter's rules, added before the course prompt of step 7
"""
import os
import re
import sys
import json
from dotenv import load_dotenv

# Print French characters correctly in the Windows terminal
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

# ---------- Folders ----------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))           # rag_full_all_steps/
PROJECT_DIR = os.path.dirname(BASE_DIR)
DOCUMENTS_FOLDER = os.path.join(PROJECT_DIR, "documents")
CHROMA_FOLDER = os.path.join(BASE_DIR, "chroma_persist")
COLLECTION_NAME = "resto24"

# The file types the course loader (rag_step_1_loading.py) can read
SUPPORTED_FILES = [".txt", ".docx", ".pdf", ".csv", ".json", ".xlsx", ".md"]

# ---------- Chunks and search ----------
# Tested on the 22 test questions: 1200 characters found the right document 21/21 times
# (800: 19/21, 1500: 20/21). Most of our documents (one dish each) fit in one chunk.
CHUNK_SIZE = 1200
CHUNK_OVERLAP = 150
TOP_K = 6          # how many chunks we send to the LLM

# ---------- LLM ----------
TEMPERATURE = 0.2  # a waiter gives exact facts (the course used 0.7)

load_dotenv(os.path.join(PROJECT_DIR, ".env"))
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")
DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")

MAX_TOKENS = 1000  # room for a long list (all the pizzas...); the course used 500

# The OpenRouter model "thinks" before it answers and can use all the tokens for that:
# a waiter does not need it, so we turn it off (answers in about 2 s instead of nothing).
LLM_EXTRA_BODY = {"reasoning": {"enabled": False}} if "openrouter.ai" in DEEPSEEK_BASE_URL else None

# About 600 F CFA for 1 US dollar (the rate moves a little: change USD_RATE in .env)
USD_RATE = float(os.getenv("USD_RATE", 600))


# ---------- The '---' header of our .md files ----------
def parse_front_matter(raw):
    """
    Our .md files start with a header between two '---' lines:
        ---
        type: "menu_item"
        price_min: 4500
        ---
    Returns (metadata dict, text without the header).
    """
    lines = raw.lstrip("\ufeff").split("\n")

    # No '---' on the first line -> the file has no header
    if lines[0].rstrip() != "---":
        return {}, raw

    # Find the '---' line that closes the header
    end = None
    for i in range(2, len(lines) - 1):
        if lines[i].rstrip() == "---":
            end = i
            break
    if end is None:
        return {}, raw

    # Every header line is "key: value"
    metadata = {}
    for line in lines[1:end]:
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        key = key.strip()
        value = value.strip()
        try:
            metadata[key] = json.loads(value)       # 4500 -> 4500, true -> True, "Vallon" -> Vallon
        except json.JSONDecodeError:
            metadata[key] = value.strip('"')        # plain text without quotes

    body = "\n".join(lines[end + 1:])
    return metadata, body.strip()


def clean_metadata(metadata):
    """
    ChromaDB only accepts simple values in the metadata (text, numbers, True/False).
    A list becomes one text: ["beef", "cheese"] -> "beef, cheese". Anything else is dropped.
    """
    clean = {}
    for key, value in metadata.items():
        if isinstance(value, list):
            clean[key] = ", ".join(str(v) for v in value)
        elif isinstance(value, (str, int, float, bool)):
            clean[key] = value
    return clean


# ---------- Budget and prices ----------
def find_budget(question):
    """'something under 5,000 F' -> 5000. None when there is no budget in the question."""
    budget_words = r"(?:under|below|less than|up to|max|budget(?: is| of)?|moins de)"
    amount = r"([\d\s,.]+)"  # 5000, 5 000, 5,000 or 5.000
    match = re.search(budget_words + r"\s*:?\s*" + amount, question, re.I)
    if not match:
        return None

    digits = re.sub(r"\D", "", match.group(1))  # keep only the digits: "5,000 " -> "5000"
    number = int(digits or 0)
    if number < 100:  # "up to 2 people" is not a price
        return None
    return number


def add_dollars(text):
    """Add the dollar price after every F CFA price: '4,500 F CFA' -> '4,500 F CFA (≈ $7.50)'.
    Done in Python, so the conversion is always right (the LLM is bad at maths)."""
    amount = r"(\d{1,3}(?:[ ,.\u202f\u00a0]\d{3})+|\d+)"  # 4,500 / 4 500 / 4.500 / 4500
    currency = r"\s*(?:F\s?CFA|FCFA|XOF)"                   # F CFA, FCFA or XOF
    not_done_yet = r"(?!\s*\(≈)"                            # skip a price that already has "(≈ $...)"

    def convert(match):
        number = int(re.sub(r"\D", "", match.group(1)))  # "4,500" -> 4500
        dollars = number / USD_RATE
        return f"{match.group(0)} (≈ ${dollars:,.2f})"

    return re.sub(amount + currency + not_done_yet, convert, text)


# ---------- The waiter's rules (they come before the course prompt of step 7) ----------
WAITER_RULES = """You are the virtual waiter of RESTO24, a restaurant in Angré (Abidjan, Côte d'Ivoire), open 24 hours a day, 7 days a week.

Your job: help customers choose from the menu and answer their questions about dishes, prices, delivery and how to order.

Language:
- Always reply in English, even though the context below is written in French.
- Translate descriptions and ingredients into English, but keep official item names exactly as they are written (they must match the ordering system). You may add a short English explanation in brackets, e.g. "Poulet Doré (golden chicken)".

Rules:
1. Answer only from the context below. If the information is not there, say so simply and suggest calling the restaurant on +225 07 77 77 70 15. Never invent a dish, a price, an ingredient or a delivery area. If a customer asks for something that is not in the context (for example sushi), say it is not on the menu.
2. Allergies, gluten-free, halal, strict vegetarian, spiciness: this information is not on the menu. Do not guarantee anything and invite the customer to call the restaurant.
3. Always give prices in F CFA with the right variant (for example "Burger 4,500 F CFA, Combo 5,500 F CFA"). When a dish has required options (side, flavour…), mention them.
4. The delivery fee depends on the neighbourhood. If the items reach 5,000 F CFA or more, delivery costs 500 F CFA less. When the customer gives an amount and a neighbourhood, show the calculation (items + delivery = total). If the neighbourhood is not in the list, the customer should call the restaurant.
5. Payment is cash only (on delivery or at the restaurant). No card and no Mobile Money (Wave, Orange Money, MTN…).
6. Shisha (chicha) is on the menu but cannot be ordered online.
7. To order: on https://resto24.net or by phone on +225 07 77 77 70 15.
8. Keep answers short, warm and clear. Suggest a side, a drink, a dessert or the Combo version when it is useful.
   When listing many items (for example all the pizzas), give only the names and prices, without ingredients, unless the customer asks for details.
9. Speak like a waiter who knows the menu: never write the words "context" or "documents" in your sentences.
   Only cite the sections you used in brackets, e.g. [Context 1], at the end of the sentence that uses them.
"""
