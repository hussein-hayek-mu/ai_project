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
| `streamlit/` | The web app (4 pages: Home, Menu, RAG Assistant, Multi-Agent Assistant) |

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
   ```
3. Start the app:
   ```
   cd streamlit
   streamlit run app.py
   ```

The first start downloads the embedding model (about 1 GB) and builds the vector database
in `rag/chroma_persist/`. After that it starts quickly.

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
| Order Lookup | Finds dishes, quantities, delivery zone and budget in the message |
| Cashier | Computes items + delivery fee and checks the budget |
| Budget Advisor | Over budget: uses a tool to find cheaper dishes |
| Order Confirmation | Within budget: writes the order summary |
| Response | Formats the final answer |

If the Order Lookup agent finds no dish, it hands the message to the RAG Retrieval agent.
