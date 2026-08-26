# ⚡ Acme Enterprise Solutions — RAG Knowledge Hub

A fully-grounded, multi-format AI-driven enterprise knowledge system powered by **LangChain**, **ChromaDB**, **Groq LLM**, **FastAPI**, and **Streamlit**.

---

## 🌟 Features

- **Multi-Format File Support**: Import `.txt`, `.pdf`, or `.json` documents via an **Import button** in the sidebar.
- **Strict Grounding**: Answers ONLY from the uploaded document. Out-of-scope questions return:
  > *"I don't know about this. I do not have access to it."*
- **Two-Layer Grounding Guard**:
  1. *Layer 1 (Semantic Score Threshold)*: Rejects queries with low semantic relevance before reaching the LLM.
  2. *Layer 2 (Strict System Prompt)*: LLM is explicitly forbidden from using outside world knowledge.
- **Multi-Interface Support**:
  - **Streamlit Web App** (`app.py`): 1-click cloud deployable with file import UI.
  - **FastAPI Backend** (`backend/server.py`): REST API with `/api/upload`, `/api/ask`, `/api/source`.
  - **CLI Assistant** (`rag_company.py`): Command-line loop, accepts any `.txt`, `.pdf`, `.json` file.
  - **Jupyter Notebook** (`RAG1.ipynb`): Step-by-step pipeline breakdown.

---

## 🧠 How the RAG Pipeline Works (Embedding + Retrieval + LLM)

### Step-by-Step Flow

```
┌─────────────────────────────┐
│  1. DOCUMENT INGESTION      │
│  .txt → read()              │
│  .pdf → pypdf.PdfReader     │
│  .json → json.loads() → str │
└──────────┬──────────────────┘
           │ raw text
           ▼
┌─────────────────────────────┐
│  2. CHUNKING                │
│  RecursiveCharacterSplitter │
│  chunk_size=500             │
│  chunk_overlap=100          │
└──────────┬──────────────────┘
           │ list of Document chunks
           ▼
┌─────────────────────────────┐
│  3. EMBEDDING               │
│  HuggingFace all-MiniLM-L6  │
│  Each chunk → 384-dim vector│
└──────────┬──────────────────┘
           │ float vectors
           ▼
┌─────────────────────────────┐
│  4. VECTOR STORE (Chroma)   │
│  In-memory cosine similarity│
│  index over all chunks      │
└──────────┬──────────────────┘
           │ at query time: similarity_search(question, k=4)
           ▼
┌─────────────────────────────┐
│  5. RETRIEVAL               │
│  Top-4 most relevant chunks │
│  joined as context string   │
└──────────┬──────────────────┘
           │ context + question
           ▼
┌─────────────────────────────┐
│  6. LLM GENERATION (Groq)   │
│  System prompt: STRICT      │
│  "Only use the context"     │
│  ChatGroq temperature=0.0   │
└──────────┬──────────────────┘
           │
           ▼
        Answer
```

### Why This Architecture?
- **Embedding** converts text semantics to math vectors, enabling similarity search.
- **Chunking with overlap** ensures facts near chunk boundaries are captured.
- **Chroma** does fast in-memory cosine similarity — no external DB needed.
- **Strict system prompt** prevents the LLM from hallucinating outside the document.
- **Temperature=0.0** makes answers deterministic, not creative.

---

## 🔗 How Streamlit Connects to RAG

`app.py` runs **entirely in-process** — there is no HTTP call to the backend when using Streamlit alone.

```
User (browser)
    │  upload .pdf / .json / .txt
    ▼
Streamlit (app.py)
    │  extract_text_from_file() → raw text
    │  init_vectorstore(text, filename) [cached with @st.cache_resource]
    │       └─ HuggingFaceEmbeddings + Chroma.from_documents()
    │  query_rag(question, vectorstore, api_key, model)
    │       └─ vectorstore.similarity_search(question, k=4)
    │       └─ ChatGroq.invoke(system_prompt + context + question)
    ▼
Answer rendered in chat UI
```

The `@st.cache_resource` decorator on `init_vectorstore()` means the embedding model and vector store are built **once** per uploaded file, not on every user message.

---

## 🔗 How the FastAPI Backend Connects to RAG

`backend/server.py` runs as a **separate process** (uvicorn), exposing HTTP endpoints. The React 3D frontend and any other client talk to it via REST.

```
Client (React / curl / Postman)
    │
    │  POST /api/upload   multipart/form-data  file=report.pdf
    ▼
FastAPI (server.py)
    │  read file bytes
    │  _extract_text(filename, bytes)  →  raw text
    │  _chunk_text(text, filename)     →  Document chunks
    │  _build_vectorstore(docs)        →  new Chroma in-memory store
    │  _current_source = filename
    ▼
    │  POST /api/ask   {"question": "What is ..."}
    ▼
FastAPI (server.py)
    │  _vectorstore.similarity_search(question, k=4)
    │  Build messages: SystemPrompt + Context + History + Question
    │  _llm.invoke(messages)
    ▼
{"answer": "...", "grounded": true, "top_score": 0.0}
```

**Key detail**: `_embeddings` (HuggingFace model) is loaded ONCE at startup in the `lifespan` handler. When `/api/upload` is called, only `_vectorstore` is rebuilt — the embedding model is reused.

---

## 📤 What Happens When You Upload a New File?

### In Streamlit (`app.py`)
1. User clicks the **"Upload document"** widget and picks a `.pdf`, `.json`, or `.txt`.
2. `extract_text_from_file(uploaded_file)` is called — routes to the right parser.
3. The extracted text is passed to `init_vectorstore(text, filename)`.
4. Because the `source_name` changed, `@st.cache_resource` generates a **new** cache key → a new Chroma vector store is built from the new document.
5. All subsequent questions are answered from the **new** document.

### In FastAPI Backend (`backend/server.py`)
1. Client sends `POST /api/upload` with the file as multipart form data.
2. Server reads the bytes, detects extension, calls `_extract_text()`.
3. Text is chunked and a **new** Chroma store replaces `_vectorstore` globally.
4. `POST /api/ask` now retrieves from the new document.

---

## ❓ Common RAG Questions — Answered

### Q1: What embedding model is used?
**`all-MiniLM-L6-v2`** from HuggingFace (sentence-transformers). It maps text to 384-dimensional vectors. It is fast, lightweight, and runs locally — no API call needed.

### Q2: What LLM is used?
**Groq API** with `groq/compound` (default). Groq runs the LLM on custom LPU hardware — extremely fast inference. You can switch models in the sidebar.

### Q3: How does the system stay grounded?
Two guards:
1. **Score threshold** (`SCORE_THRESHOLD = 0.30`): If the highest cosine similarity score is below 0.30, the LLM is never called — fallback message is returned directly.
2. **Strict system prompt**: The LLM is instructed to ONLY use the context and return exactly *"I don't know about this."* otherwise.

### Q4: Why use chunking with overlap?
Documents are split into 500-character chunks with 100-character overlap. The overlap ensures that a sentence spanning two chunk boundaries is fully present in at least one chunk, avoiding lost context.

### Q5: Why is Chroma used instead of a database like Pinecone?
Chroma runs **in-memory** — no external service, no API key, no cost. It's perfect for a single-server setup. For production at scale, Chroma can be persisted to disk or replaced with Pinecone/Weaviate.

### Q6: What does `similarity_search(question, k=4)` do?
It embeds the `question` using the same embedding model, then finds the **4 most cosine-similar chunks** in the vector store. These 4 chunks become the "context" fed to the LLM.

### Q7: How does the system handle multi-turn conversations?
The last 6 messages from chat history are appended to the LLM prompt as `HumanMessage` / `AIMessage` pairs. This gives the LLM awareness of previous turns without re-indexing anything.

### Q8: Can I use this with my own PDF?
Yes! In Streamlit: sidebar → **Import Document** → upload your `.pdf`. In the backend: `POST /api/upload` with your file. In CLI: `python rag_company.py myfile.pdf`.

### Q9: How is a JSON file handled?
The JSON is parsed with `json.loads()` and then pretty-printed with `json.dumps(indent=2)`. This turns nested JSON into a human-readable string that can be chunked and embedded just like text.

### Q10: What is fine-tuning vs RAG?
- **Fine-tuning** retrains the model weights on your data. Expensive, slow, hard to update.
- **RAG** keeps the model frozen and retrieves fresh context at query time. Cheap, fast, instant to update — just upload a new file.
This project uses **RAG only** — no fine-tuning is performed.

---

## 🚀 1-Click Streamlit Cloud Deployment

1. Push to GitHub: `https://github.com/RAJ-15012006/aiml_bootcamp`
2. Go to **[share.streamlit.io](https://share.streamlit.io)**
3. Select **Repository**: `RAJ-15012006/aiml_bootcamp`, **Branch**: `main`, **File**: `app.py`
4. Under **Advanced settings → Secrets**, add:
   ```toml
   GROQ_API_KEY = "gsk_your_groq_api_key_here"
   ```
5. Click **Deploy!** 🎉

---

## 💻 Local Setup

### 1. Install Dependencies
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure Environment
```env
# .env
GROQ_API_KEY=gsk_your_groq_api_key_here
```

### 3. Run Streamlit App
```bash
streamlit run app.py
```
Open **`http://localhost:8501`** → import any `.txt`, `.pdf`, or `.json` → start chatting.

### 4. Run FastAPI Backend
```bash
uvicorn backend.server:app --reload --port 8000
```
- Upload a file: `curl -X POST http://localhost:8000/api/upload -F "file=@report.pdf"`
- Ask a question: `curl -X POST http://localhost:8000/api/ask -H "Content-Type: application/json" -d '{"question":"What is..."}'`

### 5. Run CLI Assistant
```bash
# Default: company.txt
python rag_company.py

# Custom file (txt, pdf, json)
python rag_company.py myreport.pdf
python rag_company.py data.json
```

---

## 📂 Repository Structure

```
├── app.py              # Streamlit Web App — multi-format import + RAG chat
├── company.txt         # Default Company Knowledge Base
├── rag_company.py      # CLI RAG script — supports .txt, .pdf, .json
├── RAG1.ipynb          # Jupyter Notebook Pipeline & Tests
├── backend/
│   └── server.py       # FastAPI: /api/upload /api/ask /api/source /api/health
├── frontend/           # Vite + React + Three.js 3D Website
│   └── src/
├── requirements.txt    # All Python dependencies (includes pypdf)
└── start.sh            # Local full-stack launcher
```

---

## 🛡️ Supported File Formats

| Format | Extension | Parser Used |
|--------|-----------|-------------|
| Plain Text | `.txt` | Python `str.decode()` |
| PDF Document | `.pdf` | `pypdf.PdfReader` (page-by-page) |
| JSON Data | `.json` | `json.loads()` + pretty-dump |
