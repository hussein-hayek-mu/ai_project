# RESTO24: RAG documents for an AI waiter

The knowledge base for an AI waiter for RESTO24, a restaurant in Abidjan. The documents are in **French**, the language customers use. Prices are in F CFA (XOF).

**Data snapshot: 2026-12-16.** Read-only export of the public menu from the restaurant's live database: 149 items, 24 sections, 22 delivery zones. Customer and order data is **not** included.

## What's in this folder

| Path | What it is | Count |
|---|---|---|
| `documents/items/<tab>/<item>.md` | **One document per menu item:** description, every price variant, option groups with their rules and extra costs, orderable or not | 149 |
| `documents/sections/<tab>__<section>.md` | One document per menu section: a table of its items and prices. Answers questions like "what pizzas do you have?" | 24 |
| `documents/zones/<zone>.md` | One short document per delivery zone. Answers questions like "do you deliver to Vallon?" | 22 |
| `documents/general/restaurant-info.md` | Address, hours, contact, social media | 1 |
| `documents/general/menu-overview.md` | The 4 tabs and their sections, with price ranges | 1 |
| `documents/general/full-price-list.md` | Every item and price in one table (cheapest / most expensive / comparisons) | 1 |
| `documents/general/delivery-zones.md` | All zones by fee, the delivery discount rule, pickup | 1 |
| `documents/general/ordering-and-payment.md` | How to order, cash only, what the order statuses mean | 1 |
| `documents/general/faq.md` | Common questions, answered only from known facts | 1 |
| `all_documents.jsonl` | **The same 201 documents, one JSON object per line** (`id`, `text`, `metadata`). Usually the easiest file to load into a vector store | 1 file |
| `raw_data_snapshot.json` | The structured source data, in case you want to build documents differently or answer prices through a tool call | 1 file |
| `system_prompt.md` | A starting system prompt for the waiter | |
| `test_questions.md` | Questions and expected answers to check retrieval | |
| `QUESTIONS_FOR_THE_OWNER.md` | Facts missing from the menu. Fill them in before going live | |

## How to use them

1. **Chunking:** one document = one chunk. They're already small; don't split them further (the largest is `full-price-list.md`, which you may split by tab if your embedding model has a small limit).
2. **Embed** the `text` field. Use a multilingual embedding model, since the text is French and customers may write in French, English or a mix.
3. **Keep the metadata** (`type`, `tab`, `section`, `price_min`, `orderable`, `tags`…). You can filter on it, for example only `type: menu_item` when the question is about a dish, or `price_max <= 5000` for "something under 5 000 F".
4. **Retrieve top 4–6** and pass them to the LLM with `system_prompt.md`.

## Notes on how the documents were made

- **Official item names are unchanged** (they must match the ordering system). Where a name is short or misspelled, the document adds a clearer full name ("Pizza Poulet", "Manaïch Viande") and aliases ("Quesadias" → Quesadilla, "Ail de poulet" → wings).
- **Spelling in descriptions was fixed** (grillée, Emmental, Roquette, Penne…). The client's database was not changed.
- **Three sections have no title** in the database. They were named: Burgers; Sandwichs, Shawarmas & Quesadillas; Spécialités.
- **Tags come only from the words in the description** (beef, chicken, cheese…). Nothing about allergens, halal or vegetarian status is guessed. The waiter is told to send those questions to the restaurant.
- **Prices change.** These files are a snapshot. Regenerate them when the menu changes. If the waiter will also take orders, get the final price from the live system, not from the documents.
