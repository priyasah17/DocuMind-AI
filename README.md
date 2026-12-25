# DocuMind AI

![Python](https://img.shields.io/badge/Python-3.12-blue) ![FastAPI](https://img.shields.io/badge/FastAPI-backend-009688) ![Streamlit](https://img.shields.io/badge/Streamlit-frontend-FF4B4B)

Multi-document intelligence system: upload PDFs and ask questions across
them, with answers grounded in the document text (RAG).

**Live app:** https://documind-ai-frontend-a6kr.onrender.com
(free hosting, so the first load after idle can take a minute)

## How it works

1. A PDF is uploaded through the Streamlit frontend.
2. The FastAPI backend extracts page text (`backend/services/pdf_service.py`)
   and splits it into overlapping chunks (`chunk_service.py`).
3. Chunks are embedded with FastEmbed and stored in a FAISS index
   (`vector_service.py`).
4. A question is embedded, the closest chunks are retrieved, and Groq
   generates an answer from that context only (`llm_service.py`).
5. Each visitor gets a private session; uploaded documents expire
   automatically (`session_service.py`, `document_access.py`).

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the full layout.

## Run locally

```bash
pip install -r requirements-backend.txt
# set GROQ_API_KEY in your environment (never commit it)
uvicorn backend.main:app --reload --port 8000
```

In a second terminal:

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Tests

```bash
python -m pytest tests/ -q
```

## Tech stack

Python, FastAPI, Streamlit, FAISS, FastEmbed, Groq API, SQLite, Docker.
Deployed on Render (frontend and backend as separate services, see
`render.yaml`).

## Author

Priya Sah — Python & AI Developer
Portfolio: https://priyasah17.github.io/
