# Connecting the Streamlit interface to the RAG pipeline

This file explains, **step by step**, how your friend's Streamlit app (folder `streamlit/`) was connected to the RAG pipeline (folder `rag/`) to become the RESTO24 AI waiter.

**How to run the app:**
```bash
cd streamlit
pip install -r requirements.txt     # only the first time
streamlit run app.py
```
It opens in the browser (http://localhost:8501). Customers order **for delivery** (name, +225 phone, neighbourhood, address). The staff pages need the PIN in `streamlit/.streamlit/secrets.toml` (`1234` for the demo).

**Summary of the files touched:**

| File | Change |
|---|---|
| `rag/full_rag.py` | `answer_question()` accepts `top_k` and `temperature` (step 1); better search for "cheapest X" questions (step 8) |
| `streamlit/rag_bridge.py` | **New**: the only link between the app and the RAG (step 2) |
| `streamlit/menu_data.py` | Rewritten: the real menu, read from the documents (step 3) |
| `streamlit/app_pages/menu.py` | Real dishes, versions (Burger/Combo), required choices, F CFA (step 4) |
| `streamlit/app_pages/waiter.py` | Placeholder replaced by the real RAG waiter (step 5) |
| `streamlit/store.py`, `app_pages/settings.py`, `app_pages/knowledge_base.py` | Settings really used; real knowledge base (step 6) |
| `streamlit/app.py`, `app_pages/home.py`, `dashboard.py`, `kitchen.py` | RESTO24 name, F CFA, fake data removed (step 7) |
| `streamlit/requirements.txt` | RAG libraries added |
| `rag/full_rag.py`, `streamlit/rag_bridge.py`, `streamlit/app.py` | Faster page loading (step 9) |
| `streamlit/menu_data.py`, `app_pages/menu.py`, `app.py`, `home.py`, `kitchen.py`, `waiter.py` | Delivery details required before ordering (step 10) |

---

## Step 0: What the Streamlit app was before

The app was a **generic demo**, not connected to anything:

| Part | Before |
|---|---|
| Restaurant | "Cedar Table", a fake Lebanese menu of 13 dishes typed by hand (`menu_data.py`), prices in **$** |
| Ask the Waiter | A **placeholder**: it only repeated the question ("The AI waiter is not connected yet") |
| Knowledge Base | Uploads were **only listed**: no file was read or indexed. The "Test the search" button did nothing |
| AI Settings | Temperature and top-k were saved but **never used**; model = "Not connected yet" |
| Menu filters | "Vegetarian" and "allergens" fields typed by hand for the fake dishes |
| Language | A radio button (English / Arabic / French) that did nothing |

Its **structure is good and was kept**: multi-page navigation, the customer and staff pages, the staff PIN, the shared `store.py` for orders, and the reply format `answer + sources`.

---

## Step 1: Let the app change the RAG settings (`rag/full_rag.py`)

**Problem.** The AI Settings page has sliders for *temperature* and *top-k*, but `answer_question()` always used the fixed values `TEMPERATURE` and `TOP_K` from the top of `full_rag.py`.

**What was done.** Two optional parameters were added, with the old values as defaults:
- `answer_question(question, history, collection, top_k=TOP_K, temperature=TEMPERATURE)`
- `generate_answer(messages, temperature=TEMPERATURE)`

`answer_question()` passes `top_k` to `retrieve_relevant_chunks()` and `temperature` to `generate_answer()`. The terminal chat (`python full_rag.py`) and `test_rag.py` work exactly as before, because they don't pass these arguments and get the defaults.

---

## Step 2: One "bridge" file between Streamlit and the RAG (`streamlit/rag_bridge.py`, new)

**Idea.** Only **one file** of the app talks to the RAG code. The pages call simple functions from `rag_bridge.py` and never touch ChromaDB or DeepSeek themselves. If the RAG changes, only this file needs updating.

**What it does:**

1. **Makes `rag/` importable.** `rag/` is a sibling folder of `streamlit/`, so Python can't find `full_rag.py` by itself. The bridge adds `../rag` to `sys.path`, then does `import full_rag`.

2. **Loads the heavy parts only once: `load_rag()` with `@st.cache_resource`.** Streamlit **re-runs the whole page script at every click**. Without caching, the embedding model (1 GB) would reload every time someone typed a message. `@st.cache_resource` runs the function once per server and gives the same result to every user and every rerun. It opens the ChromaDB collection (building it if needed), loads the embedding model and builds the keyword (BM25) index. The first visit shows *"Loading the AI waiter…"*; after that it's instant.

3. **Runs one waiter turn: `get_waiter_reply(question, messages, settings)`.**
   - Converts the chat history from Streamlit's format to the RAG's format (`to_rag_history()`). The chat page stores each waiter reply as a dict `{answer, sources, steps}`, but the RAG only needs the answer text.
   - Calls `full_rag.answer_question(...)` with the top-k and temperature from the AI Settings page.
   - Returns the format the chat page already expected: `answer`, `sources` (the retrieved chunks, shown under the answer) and `steps`, a readable trace of what the RAG did: whether the follow-up was rewritten, how many chunks were found, whether the budget filter or the comparison search was used, and which model wrote the answer. This replaces the fake "agents" list of the placeholder.

4. **Functions for the Knowledge Base page:**
   - `search_documents()`: the search without the LLM (free), to test retrieval.
   - `knowledge_base_summary()`: lists what is really in the index (document, type, number of chunks).
   - `save_uploaded_file()`, `list_uploaded_files()`, `remove_uploaded_files()`: uploaded files go to `documents/uploads/`. **Only that folder can be deleted from the app**, never the restaurant's own documents.
   - `refresh_index()` / `rebuild_index()`: clear the cache and reload. Because of the *fingerprint* (issue 8 in `HOW_THE_9_ISSUES_WERE_SOLVED.md`), `full_rag` notices that the files changed and re-indexes by itself.

---

## Step 3: The real RESTO24 menu instead of the fake one (`streamlit/menu_data.py`)

**Problem.** The menu was 13 Lebanese dishes typed by hand, in dollars. The Menu page and the AI waiter would show **two different restaurants**.

**What was done.** `menu_data.py` now **reads the same 149 documents** the AI waiter uses (`documents/items/**/*.md`). The menu page and the waiter can't disagree, and when the documents are regenerated with new prices, restarting the app updates both.

For each document it reads:
- the **header** (with `full_rag.parse_front_matter()`, the same function the RAG uses): name, tab, section, `orderable`;
- the **`## Prix`** section, giving the **versions** and their prices: `- Burger : 4 500 F CFA` and `- Combo : 5 500 F CFA` become `[{"label": "Burger", "price": 4500}, {"label": "Combo", "price": 5500}]`;
- the **`## Options à choisir`** section, giving the **choices**: `- **Parfum** (choix obligatoire, 1 seul choix) : Vanille (sans supplément), Oreo (+500 F CFA)` becomes a *required* group "Flavour" with the extra prices;
- the description and the other names a dish goes by ("Quesadias" is also called Quesadilla).

These lines are read with **regular expressions** (`PRICE_LINE_RE`, `OPTION_LINE_RE`, `CHOICE_RE`). That works because every document was generated with exactly the same format. Checked result: **149 dishes**, 15 with versions, 16 with choices, 2 that can't be ordered (Chicha, Chicha VIP).

The interface is in English, so the 4 tabs and the option names get English labels (`TAB_LABELS`, `OPTION_LABELS`): "Petit Déjeuner" → "Breakfast", "Accompagnement" → "Side". The official dish names stay in French because they must match the ordering system. `format_price(4500)` gives `"4,500 F CFA"` everywhere in the app.

**Removed on purpose: "vegetarian" and "allergens".** The real menu does not give this information, and the documents say clearly *not to guess it* (the waiter tells customers to call the restaurant). Keeping an "Avoid allergens" filter would have been **dangerous**: a customer could believe a dish is nut-free when nobody checked.

---

## Step 4: The Menu & Order page (`streamlit/app_pages/menu.py`)

- **Browsing:** a *Category* selector (the 4 tabs), a *Section* filter and a *Max price* slider in F CFA. The **search** looks through the whole menu (names, other names, descriptions). Dishes are grouped under their section title. Showing one category at a time keeps the page fast (149 dishes at once would be slow).
- **Each dish** shows its prices ("Burger 4,500 F CFA · Combo 5,500 F CFA"), its description and the list of choices.
- **"➕ Add" opens a small pop-up** (`st.popover`) with:
  - the **version** (Burger / Combo…) when there are several;
  - one field per **option group**: a required choice is a list with no "none" option; an optional one has "No, thanks"; "up to 3 extras" is a multi-select limited to 3;
  - the quantity.
- **The price is calculated**: version price + extra costs of the chosen options. The order line gets a clear name, e.g. `Formule Resto24 – Oeuf au plat, Dinde, Chocolat, Nespresso, Jus de pomme`.
- **Chicha can't be ordered** (`orderable: false`): no Add button, and a message to ask the staff instead.
- The order summary shows the total in F CFA and "Payment is cash only".

**A bug found by testing and fixed.** At first the button received the choices as arguments (`args=(dish, variant, options, qty)`). Streamlit computes these arguments **when it draws the button**, so if a customer changed the quantity and clicked "Add" immediately, the **old** values were used: *Combo ×2* was added as *Burger ×1*. Now `add_to_order(dish)` reads the choices from `st.session_state` **at the moment of the click** (`read_choices()`).

---

## Step 5: The Ask the Waiter page (`streamlit/app_pages/waiter.py`)

The placeholder `get_waiter_reply()` was **deleted** and replaced by the real one from `rag_bridge.py`:

```python
history = list(st.session_state.messages)          # the conversation BEFORE this question
reply = get_waiter_reply(question, history, get_store()["settings"])
```

- **Conversation memory:** the previous messages are sent, so follow-ups work. Tested: *"I want 4,000 F of food delivered to Palmeraie, what's the total?"* → 6,500 F CFA, then *"And for 6,000 F?"* → rewritten for the search as *"What is the total for a 6,000 F CFA food order delivered to Palmeraie?"* → **8,000 F CFA** (correct, with the discount).
- **The settings of the AI Settings page are used** (temperature, top-k).
- Under each answer:
  - **📚 Sources**: the chunks that were really retrieved (document, chunk id, text);
  - **🔍 How I found the answer**: the steps of the RAG (rewritten question, hybrid search, budget filter, price comparison, model used). This replaces the fake "agents" and is useful for **showing how RAG works during the presentation**.
- A welcome message and example questions about RESTO24.
- `load_rag()` at the top of the page loads the AI once. The first visit shows a spinner, and every later visit is instant.
- Questions are still saved for the staff dashboard, as before.

---

## Step 6: Settings, store and Knowledge Base (staff pages)

**`store.py`**: the default settings are now the **tested values** from `full_rag.py` (temperature 0.2, top-k 6, the real model name) instead of fake values (0.3 / 3 / "Not connected yet"). The fake `documents` list was removed, because the knowledge base is now the real index.

**AI Settings (`settings.py`)**:
- shows the real model (from `.env`, read-only);
- the temperature and top-k sliders are **really used** by the waiter (step 1);
- a **"Back to recommended values"** button;
- a warning if the API key is missing;
- the fixed RAG settings (embedding model, chunk size, type of search) are shown for information.

**Knowledge Base (`knowledge_base.py`)**, which used to be a fake list:
- shows **what is really in the vector database**: number of documents and chunks, a table of every document (folder, type, number of chunks), and a chart per folder;
- **real upload**: files (PDF, TXT, MD, DOCX) are saved in `documents/uploads/`, then the index is **rebuilt automatically** and the waiter can use them right away;
- "Remove uploaded files" deletes **only** `documents/uploads/`, never the restaurant's documents (the old "Remove all documents" button would have been dangerous now that it's real);
- **"Test the search"** really runs: it shows the retrieved chunks **without calling the LLM** (free). It's useful for checking why the waiter answered something;
- the old "chunk size / overlap" fields were removed, because chunking follows the documents' structure (issue 2 of the other file), not a fixed size.

---

## Step 7: The other pages (`app.py`, `home.py`, `dashboard.py`, `kitchen.py`)

- **The name RESTO24** is used everywhere (title, sidebar: *"Your AI waiter · Angré, Abidjan · open 24/7"*).
- **All prices in F CFA** (sidebar total, Home, Dashboard revenue, Kitchen) with `format_price()`.
- **Home:** the "vegetarian dishes" count (unknown data) was replaced by the number of categories, and a line was added with the address, opening hours, phone and "cash only".
- **Dashboard:** the charts use the real menu (dishes per category, average price per category in F CFA), and the "Documents" number comes from the real index.
- **Kitchen:** unchanged except the price format. Orders show the full line name, so the kitchen sees the options (e.g. "1 boule de glace – Oreo").
- **The Language button was removed.** You decided the application is in English. The waiter always answers in English (see `rag/system_prompt_en.md`), so a French/Arabic button would have promised something that doesn't happen.

---

## Step 8: An improvement to the RAG found while testing the interface (`rag/full_rag.py`)

In the Knowledge Base's "Test the search", the short query **"cheapest pizza"** returned the **pasta (Pâtes)** section first. In vector space "pizza" and "pâtes" are close, and the comparison step only used vectors. (The full question "What is the cheapest pizza?" worked, which is why the 22 tests didn't catch it.)

**Fix:** the new function `search_summary_tables()` (used for "cheapest / most expensive / cheap…" questions):
1. puts first a **section whose name is in the question**, using the `section` metadata ("pizza" → section "Pizza"), like the dish-name matching;
2. then fuses the vector ranking **and** the keyword ranking of the section and price-list documents (Reciprocal Rank Fusion, like the main search).

Checked: "cheapest pizza", "cheapest burger", "cheap dessert", "cheapest breakfast", "a cheap juice" and "most expensive pasta" now all find the right section. The 22 tests still pass (21/21 retrieval).

---

## Step 9: Faster page loading (lazy imports + background preload)

**Problem.** Pages took about **10–15 seconds** to appear the first time. Measurements:

| What | Time |
|---|---|
| Importing `sentence_transformers` (pulls in PyTorch) | 6.6 s |
| Importing `chromadb` | 1.8 s |
| Loading the embedding model (1 GB) | 5.8 s |
| Drawing a page once everything is loaded | **< 0.1 s** |

So drawing the pages wasn't the problem. **Every** page imports `menu_data.py`, which imported `full_rag.py`, which imported PyTorch and ChromaDB **at the top of the file**. Even the Home page, which needs no AI, waited for them. (This happens each time the server process starts; Streamlit also restarts it when code files are edited.)

**Fix 1: lazy imports (`rag/full_rag.py`).** The heavy libraries are now imported **inside the functions that use them**: `SentenceTransformer` in `get_embedder()`, `chromadb` in `get_vector_db_client()`, `OpenAI` in `get_llm_client()`. Importing `full_rag` is now light, so the Menu page (which only needs `parse_front_matter()`) no longer waits for PyTorch. The terminal chat and the tests work exactly as before.

**Fix 2: background preload (`streamlit/rag_bridge.py` + `app.py`).** `app.py` calls `start_preloading()` on the first visit. It starts a **background thread** that loads the vector database, the embedding model and the keyword index while the customer looks at the Home or Menu page. `@st.cache_resource` makes sure the thread starts only once per server. A lock (`_load_lock`) prevents the thread and the waiter page from loading the model twice at the same time. When the customer opens Ask the Waiter, the AI is usually already loaded.

The Dashboard now counts the documents from the files (`list_document_files()`) instead of opening the AI index, so it doesn't wait either.

**Result:**

| | Before | After |
|---|---|---|
| Home / Menu / Kitchen pages, first visit | ~10 s | **0.5 s** |
| Ask the Waiter, first visit | ~15 s | ready if the customer spent ~15 s on another page; otherwise it waits only for the time left |
| Any page after that | fast | fast |

**If it's still too slow on a weak computer:** switch to the smaller embedding model `intfloat/multilingual-e5-small` (`EMBEDDING_MODEL` in `full_rag.py`). It loads faster, but finds documents a little less well. Re-run `rag/test_rag.py` to compare (the index rebuilds automatically).

---

## Step 10: Delivery details required before ordering (name, phone, location)

**Request.** When ordering, the customer must enter a **name**, a **phone number starting with +225** and a **location**, and the order button must not work while a field is empty.

> Note: the request said "+255", but that is Tanzania's code. RESTO24 is in Côte d'Ivoire (**+225**, like the restaurant's number +225 07 77 77 70 15), so +225 is used. It is **one setting** in `streamlit/menu_data.py` (`PHONE_PREFIX`) if it needs to change.

**1. Delivery zones and rules (`streamlit/menu_data.py`)**
- `load_zones()` reads the **22 delivery zones** from `documents/zones/*.md` (name + fee), the same documents the AI waiter uses. The location list and the waiter's answers can't disagree.
- `delivery_fee(zone, items_total)` applies the restaurant's rule: the zone's fee, **minus 500 F CFA when the items reach 5,000 F CFA**. Checked: Palmeraie 4,000 F → fee 2,500 F; Palmeraie 6,000 F → fee 2,000 F (the same as test questions 17 and 18).
- `is_valid_phone()` accepts **+225 followed by exactly 10 digits**. Spaces, dashes and dots are allowed while typing (`+225 07 12 34 56 78`) and removed before checking (`clean_phone()`).

**2. The order form (`streamlit/app_pages/menu.py`)**

Under the dishes of "🧾 Your order", a **🛵 Delivery details** block, with every field required (*):
- **Full name** (at least 2 characters);
- **Phone number**, which **already starts with "+225 "** so the customer only types the 10 digits;
- **Neighbourhood**: a list of the 22 zones, each showing its delivery fee, plus a line "not in the list? call us";
- **Address**: street, building, landmark.

Then the totals: **Items + Delivery = Total to pay (cash)**, with a message when the 500 F CFA discount applies.

**3. The "Place order" button is locked until everything is valid**
- `order_problems()` lists what is missing: no dish, name, phone, wrong phone format, neighbourhood, address.
- While the list is not empty, the button is **disabled** (`disabled=True`) and a yellow message says exactly what to fix, e.g. *"To place your order: the phone number must be +225 followed by 10 digits; choose your neighbourhood."*
- `place_order()` **checks again** at the moment of the click (safety: the button's state comes from the previous screen refresh).

**4. The table number was replaced by the customer's details**

With a delivery address, the old **table number** no longer made sense, so:
- `app.py`: the "Table number" field was removed from the sidebar. The phone field starts with "+225 ". The customer's details are **kept while browsing other pages**, because Streamlit forgets a field's value when its page is not shown, and re-assigning the keys on every page (`st.session_state[key] = st.session_state[key]`) prevents that.
- An order now stores `customer` (name, phone, zone, address), `items_total`, `delivery_fee` and `total`.
- **Kitchen**: each order shows the customer's name, phone, neighbourhood and address, and the total with the delivery fee.
- **Home**: "Your orders" shows the orders placed **from this browser** (`my_order_ids`) instead of "orders of table N".
- The questions log of the Dashboard records the customer's name instead of the table.

**Tested (AppTest):**

| Step | Place order button | Message |
|---|---|---|
| Dish added, nothing filled | 🔒 disabled | enter your name; enter your phone number; choose your neighbourhood; enter your address |
| Name + phone **+255** 07 12 34 56 78 | 🔒 disabled | the phone number must be +225 followed by 10 digits… |
| Phone **+225** 07 12 34 56 78 | 🔒 disabled | choose your neighbourhood; enter your address |
| + Palmeraie | 🔒 disabled | enter your address; totals: items 4,500 + delivery 2,500 = **7,000 F CFA** |
| + address | ✅ enabled | none: the order is sent, the cart is emptied |

Then: the Kitchen shows *"Order #1 — Awa Koné · 7,000 F CFA (delivery 2,500 F CFA) · 📞 +2250712345678 · 📍 Palmeraie — Rue des Jardins…"*, and Home shows the order with its status.

---

## How it was tested

1. **Each page was run automatically** with Streamlit's test tool (`streamlit.testing.v1.AppTest`): Home, Menu, Waiter, Kitchen, Dashboard, Settings and Knowledge Base, with no errors. (Run alone, without the main app, the Home page complains that its `page_link` targets aren't registered; inside the real app with `st.navigation` this works.)
2. **Menu & order:** Cheese Burger **Combo ×2** + **1 boule de glace – Oreo** (+500) + **Salade Avocat – Avec poulet** (+2,000) → total **21,500 F CFA** (correct). The Chicha has no Add button.
3. **Waiter:** a question plus a follow-up with DeepSeek: correct totals (6,500 then 8,000 F CFA), the follow-up was rewritten, and the sources and steps were shown.
4. **The real server** was started (`streamlit run app.py`): it starts and answers.
5. **RAG tests** (`python rag/test_rag.py`): still 21/21.

---

## Limitations to know (and ideas for later)

- **Orders, questions and settings live in memory** (`store.py`, `@st.cache_resource`): they **disappear when the server restarts**. For a real restaurant they would go in a database (SQLite, for example).
- Orders are **delivery** orders (step 10). **Takeaway** (pick up at the restaurant, no fee) could be added as a second choice.
- **Dish descriptions are shown in French** (as on the real menu). The waiter translates when asked.
- The staff PIN (`1234`) is for the demo only.
- The menu is read when the app starts: after regenerating the documents, **restart** the app. The AI index updates by itself.
