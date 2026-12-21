# RESTO24 AI Waiter

CSC 390 Generative AI – final project.

An AI assistant for RESTO24, a restaurant in Abidjan. It answers customer questions from the
restaurant's own documents (RAG) and uses a team of agents (LangGraph) to handle orders.

## Project structure

| Folder | What is inside |
|---|---|
| `documents/` | The knowledge base: one file per dish, menu section, delivery zone + general info (French) |
| `rag/full_rag.py` | The RAG pipeline: load → chunk → embed → ChromaDB → search → LLM → answer with sources |
| `multi_agent/multi_agent.py` | The multi-agent workflow (LangGraph): 8 agents sharing one state |
| `streamlit/` | The web app (see below) |

## How to run

1. Install the libraries:
   ```
   pip install -r streamlit/requirements.txt
   ```
2. Create a `.env` file in this folder (DeepSeek through OpenRouter):
   ```
   DEEPSEEK_API_KEY=your-openrouter-key
   DEEPSEEK_BASE_URL=https://openrouter.ai/api/v1
   DEEPSEEK_MODEL=deepseek/deepseek-v4.1-flash-20260910
   ADMIN_PASSWORD=choose-a-staff-password
   USD_RATE=600            # optional: F CFA for 1 US dollar
   ```
3. Start the app:
   ```
   cd streamlit
   streamlit run app.py
   ```

The first start downloads the embedding model (about 1 GB) and builds the vector database
in `rag/chroma_persist/`. After that it starts quickly.

## The web app

Customers see 4 pages. After the staff log in (🔐 at the bottom of the sidebar), 4 staff pages appear in the top menu.

| Page | Who | What it does |
|---|---|---|
| 🏠 Home | customer | How it works, quick facts, the status of my orders |
| 🍽️ Menu & Order | customer | Filter the dishes, fill the cart, send the order to the kitchen |
| 💬 Ask the Waiter | customer | Chat with the RAG waiter. A toggle above each answer shows steps 5–7 (search, prompt, sources) |
| 🤖 Order Assistant | customer | Chat with the agents. A toggle shows which agents worked and the graph path. A checked order can be sent to the kitchen |
| 📊 Dashboard | staff | Orders, revenue, messages to the AI, agent paths, menu charts |
| 🧑‍🍳 Kitchen Orders | staff | New → Preparing → Delivered |
| 📚 Knowledge Base | staff | Upload or remove documents (added to ChromaDB right away), test the search, see steps 1–4 |
| ⚙️ AI Settings | staff | Temperature and top-k used by the waiter chat |

Two kinds of memory are used:

| | `st.session_state` | `get_store()` in `store.py` |
|---|---|---|
| Visible to | one browser tab | every user |
| Holds | customer (name + phone), cart, chat history, `is_staff` | orders, customer messages, AI settings |

**Customers** sign in with a name and phone number (in the sidebar, or in the small form that opens
when they click *Add* or *Send to kitchen*). The phone number tells one customer from another:
*My orders* finds a customer's orders by phone number, even after a refresh or on another device.

**Staff** log in with `ADMIN_PASSWORD` from `.env`. Uploaded files are saved in `documents/uploads/`.
Orders and customer messages are saved in `streamlit/data.json`, so a restart does not lose them.
Every price is shown in F CFA with the approximate dollar price, e.g. `4,500 F CFA (≈ $7.50)`.

The Streamlit code follows the teammate's reference app and the course file `streamlit_what_to_use.py`.

You can also run each part alone in the terminal:
```
cd rag
python full_rag.py            # chat with the RAG waiter
python test_rag.py            # check retrieval on 22 test questions
cd ../multi_agent
python multi_agent.py         # run the agents on 3 examples
```

## The agents

| Agent | Job |
|---|---|
| Classifier | Decides if the message is a question or an order |
| RAG Retrieval | Finds the right chunks in ChromaDB |
| Menu Answer | Writes the answer from those chunks |
| Order Lookup | The LLM reads the order (plurals, English names...), Python checks every dish against the menu |
| Cashier | Computes items + delivery fee and checks the budget |
| Budget Advisor | Over budget: uses a tool to find cheaper dishes |
| Order Confirmation | Within budget: writes the order summary |
| Response | Adds the dollar prices and formats the final answer |

If the Order Lookup agent finds no dish, it hands the message to the RAG Retrieval agent.
