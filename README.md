# AuroraCommerce Assistant — Hybrid RAG + SQL AI Assistant

Hybrid RAG + SQL AI assistant with smart routing, safe read-only text-to-SQL, citations and honest refusal.

Most chatbots only search documents, but real business questions often need both a policy rule and a database record — for example, *“Is this order still refundable?”* This assistant routes every question first — **RAG, SQL, HYBRID, or REFUSE** — then answers with evidence instead of guessing.

## Screenshots

### Streamlit frontend

![AuroraCommerce Assistant frontend](assets/media-generation-linkedin-project-showcase-imag-0-d8291264-490e-4997-ae01-829b7b30394b.webp)

### Architecture

![Hybrid Chatbot architecture](assets/media-generation-linkedin-infographic-image-arc-0-3e643aff-d199-491b-af7e-e6740c83f219.webp)

## Features

- **Hybrid reasoning:** combines document retrieval and database records in one answer.
- **Smart routing:** each question is classified as RAG, SQL, HYBRID, or REFUSE before answering.
- **Safe text-to-SQL:** generated SQL is validated as read-only; write and delete queries are blocked.
- **Citations:** answers include sources and retrieval scores, so they are not black-box responses.
- **Honest refusal:** when evidence is missing, the assistant refuses instead of hallucinating.
- **Prompt-injection protection:** built into the routing layer.
- **Transparent UI:** the Streamlit interface shows the chosen route, latency, generated SQL, and result rows.

## Architecture

1. **Router** (`router.py`) classifies the question and screens for prompt injection.
2. **RAG path** (`rag.py`) retrieves relevant policy/document chunks from a FAISS index built with SentenceTransformers embeddings.
3. **SQL path** (`sql_engine.py`) generates SQL for the SQLite database, validates it as read-only with sqlglot, and executes it safely.
4. **Pipeline** (`pipeline.py`) combines the evidence, calls the LLM (`llm.py`) to compose a grounded answer with citations, or refuses when evidence is insufficient.
5. **Frontend** (`app.py`) presents the answer, route, latency, SQL, and rows in Streamlit.

## Tech stack

- Python
- Streamlit
- FAISS
- SentenceTransformers
- SQLite
- sqlglot
- LLM APIs

## Project structure

```text
app.py           Streamlit UI
router.py        Question routing and prompt-injection checks
rag.py           Document retrieval (FAISS + embeddings)
sql_engine.py    Safe read-only text-to-SQL
pipeline.py      End-to-end answer pipeline
llm.py           LLM API integration
config.py        Configuration
eval.py          Evaluation helpers
seed_data/       Seed documents and data
assets/          Screenshots and architecture images
```

## Getting started

```bash
pip install -r requirements.txt
streamlit run app.py
```

Configure your LLM API credentials as required by `config.py` before running.

## Why I built this

Production AI is routing, retrieval, SQL safety, and grounding — not just prompting. This project explores how to answer business questions with verifiable evidence from both documents and structured data.
