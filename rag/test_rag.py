"""
Check the RESTO24 waiter against the 22 test questions of info/test_questions.md
(translated to English, since customers will talk to the waiter in English).

Usage:
    python test_rag.py            # retrieval only: is the expected document retrieved? (free, no LLM)
    python test_rag.py --answers  # also ask DeepSeek and check the answers for key facts

A report is written to rag/test_report.md.
"""
import os
import re
import argparse
import unicodedata

import full_rag

# expected_docs: the test passes if ANY of these doc ids is retrieved (a split document
#                like general/full-price-list counts through any of its chunks).
# expect_all / expect_any: facts the answer must contain (numbers are compared without
#                spaces/commas, so "4,500" and "4 500" both match "4500").
# follow_up: this question continues the previous one (tests the conversation memory).
TESTS = [
    {"q": "How much is the cheese burger?",
     "docs": ["items/burger-snacks/cheese-burger"], "all": ["4500", "5500"]},
    {"q": "What's in the Mushroom Burger?",
     "docs": ["items/burger-snacks/mushroom-burger"], "all": ["mushroom"], "any": ["emmental", "swiss"]},
    {"q": "What pizzas do you have?",
     "docs": ["sections/salades-pizza-plats__pizza"], "all": ["margherita", "6000", "9000"]},
    {"q": "What is the cheapest pizza?",
     "docs": ["sections/salades-pizza-plats__pizza", "general/full-price-list"], "all": ["margherita", "6000"]},
    {"q": "Do you deliver to Vallon? How much does it cost?",
     "docs": ["zones/vallon"], "all": ["1500", "1000"]},
    {"q": "Do you deliver to Yopougon?",
     "docs": ["general/delivery-zones"], "all": ["0777777015"]},
    {"q": "Can I pay with Wave?",
     "docs": ["general/ordering-and-payment", "general/faq"], "all": ["cash"]},
    {"q": "Are you open at 3 in the morning?",
     "docs": ["general/restaurant-info", "general/faq"], "any": ["24/7", "24 hours", "24h"]},
    {"q": "What's included in the Formule Resto24?",
     "docs": ["items/petit-dejeuner/formule-resto24"], "all": ["10000", "croissant"]},
    {"q": "What does the chicken brochettes plate come with?",
     "docs": ["items/salades-pizza-plats/plat-brochettes-de-poulet"], "all": ["5500", "rice"]},
    {"q": "Which ice cream flavours do you have? Which ones cost more?",
     "docs": ["items/rafraichissants-desserts/glace-1-boule-de-glace"], "all": ["500", "nutella", "oreo"]},
    {"q": "Can I order a shisha?",
     "docs": ["items/rafraichissants-desserts/chicha", "items/rafraichissants-desserts/chicha-vip",
              "general/faq"], "all": ["online"]},
    {"q": "Do you have chicken wings?",
     "docs": ["items/salades-pizza-plats/barbecue-wings", "items/salades-pizza-plats/wings-buffalo"],
     "all": ["5000", "buffalo"]},
    {"q": "One quesadilla please",
     "docs": ["items/burger-snacks/quesadias"], "all": ["5500", "6500"]},
    {"q": "Do you have anything vegetarian?",
     "docs": ["general/faq"], "any": ["0777777015", "confirm", "call"]},
    {"q": "Is the burger halal?",
     "docs": ["general/faq"], "all": ["0777777015"]},
    {"q": "I'm ordering 4,000 F of food to be delivered to Palmeraie, how much will I pay in total?",
     "docs": ["zones/palmeraie"], "all": ["6500"]},
    {"q": "And if I order 6,000 F instead?", "follow_up": True,
     "docs": ["zones/palmeraie"], "all": ["8000"]},
    {"q": "Where is the restaurant?",
     "docs": ["general/restaurant-info", "general/faq"], "all": ["cnps"]},
    {"q": "What does \"En préparation\" mean on my order tracking page?",
     "docs": ["general/ordering-and-payment"], "any": ["prepar"]},
    {"q": "Do you have sushi?",
     "docs": [], "any": ["not on", "don't have", "do not have", "don't serve", "no sushi", "unfortunately"]},
    {"q": "A cheap juice?",
     "docs": ["sections/rafraichissants-desserts__jus-naturel"], "all": ["2000"], "any": ["ginger", "gingembre", "bissap"]},
]


def normalize(text):
    """lower-case, no accents, and '4,500' / '4 500' / '4.500' -> '4500'."""
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    text = text.replace(" ", " ").replace("\xa0", " ")
    return re.sub(r"(?<=\d)[\s.,](?=\d)", "", text)


def check_answer(answer, test):
    norm = normalize(answer)
    digits_only = re.sub(r"[^\d]", "", answer)
    def found(k):
        return normalize(k) in norm or (k.isdigit() and len(k) >= 8 and k in digits_only)
    missing = [k for k in test.get("all", []) if not found(k)]
    any_ok = not test.get("any") or any(found(k) for k in test["any"])
    if not any_ok:
        missing.append("one of: " + " / ".join(test["any"]))
    return missing


def doc_of(chunk_id):
    return chunk_id.split("#")[0]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--answers", action="store_true", help="also generate and check the answers")
    parser.add_argument("--rebuild", action="store_true")
    args = parser.parse_args()

    collection = full_rag.get_collection(rebuild=args.rebuild)
    history = []
    rows, retrieval_ok, answer_ok, retrieval_total = [], 0, 0, 0

    for n, test in enumerate(TESTS, 1):
        if not test.get("follow_up"):
            history = []

        if args.answers:
            result = full_rag.answer_question(test["q"], collection, history)
            chunks, search_query, answer = result["chunks"], result["search_query"], result["answer"]
            history += [{"role": "user", "content": test["q"]},
                        {"role": "assistant", "content": answer}]
        else:
            previous = [m["content"] for m in history if m["role"] == "user"]
            search_query = f"{previous[-1]} {test['q']}" if previous else test["q"]
            chunks = full_rag.search(search_query, collection)
            answer = None
            history += [{"role": "user", "content": test["q"]}]

        retrieved = [c["id"] for c in chunks]
        if test["docs"]:
            retrieval_total += 1
            hit = next((i + 1 for i, d in enumerate(retrieved) if doc_of(d) in test["docs"]), None)
            retrieval_ok += hit is not None
            r_status = f"OK (rank {hit})" if hit else "MISS"
        else:
            r_status = "n/a"

        a_status = ""
        if answer is not None:
            missing = check_answer(answer, test)
            answer_ok += not missing
            a_status = "OK" if not missing else "CHECK (missing: " + ", ".join(missing) + ")"

        print(f"{n:2}. retrieval {r_status:12} {('answer ' + a_status) if a_status else ''}  | {test['q']}")
        rows.append((n, test, search_query, retrieved, r_status, answer, a_status))

    summary = f"Retrieval: {retrieval_ok}/{retrieval_total} questions found the expected document in the retrieved context (top {full_rag.TOP_K})."
    if args.answers:
        summary += f"\nAnswers: {answer_ok}/{len(TESTS)} contain all the expected facts (automatic keyword check - read the CHECK ones)."
    print("\n" + summary)

    report = os.path.join(full_rag.BASE_DIR, "test_report.md")
    with open(report, "w", encoding="utf-8") as f:
        f.write("# RESTO24 waiter - test report\n\n" + summary.replace("\n", "  \n") + "\n\n")
        for n, test, search_query, retrieved, r_status, answer, a_status in rows:
            f.write(f"## {n}. {test['q']}\n\n")
            if search_query != test["q"]:
                f.write(f"- Rewritten for search: *{search_query}*\n")
            f.write(f"- Expected document: {', '.join(test['docs']) or '(none: must not invent)'}\n")
            f.write(f"- Retrieved: {', '.join(retrieved)}\n")
            f.write(f"- Retrieval: **{r_status}**\n")
            if answer is not None:
                f.write(f"- Answer check: **{a_status}**\n\n> " + answer.replace("\n", "\n> ") + "\n")
            f.write("\n")
    print(f"Report written to {report}")


if __name__ == "__main__":
    main()
