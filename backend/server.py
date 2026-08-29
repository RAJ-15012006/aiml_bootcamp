"""
backend/server.py
=================
FastAPI server that exposes the RAG pipeline as a REST API.

Endpoints:
  POST /api/ask        { "question": "...", "history": [...] }
                       → { "answer": "...", "grounded": bool, "top_score": float }

  POST /api/upload     multipart/form-data  file=<.txt | .pdf | .json>
                       → { "status": "ok", "source": "filename", "chunks": N }

  GET  /api/source     → { "source": "filename" }
  GET  /api/health     → { "status": "ok" }

The RAG pipeline is initialized ONCE on startup from company.txt.
When /api/upload is called the vector store is rebuilt from the uploaded file.
Supported file types: .txt, .pdf, .json
"""

from __future__ import annotations

import io
import json
import os
import sys
from pathlib import Path
from typing import Optional, List, Dict, Any
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

# ── Make sure the project root is on sys.path ──
ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv
load_dotenv(ROOT / ".env", override=True)

from langchain_core.documents import Document
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from langchain_text_splitters import RecursiveCharacterTextSplitter

# ──────────────────────────────────────────────
# CONFIG
# ──────────────────────────────────────────────
COMPANY_FILE = ROOT / "company.txt"
EMBED_MODEL  = "all-MiniLM-L6-v2"
GROQ_MODEL   = os.environ.get("GROQ_MODEL", "groq/compound")

FALLBACK_MSG = "I don't know the answer and I don't have access to it."

SYSTEM_PROMPT = (
    "You are a knowledge-base assistant. "
    "Your ONLY data source is the context passages provided below and the conversation history. "
    "You MUST NOT use any knowledge from outside the context. "
    "If the answer cannot be found in the provided context, respond with EXACTLY this phrase "
    'and nothing else: "I don\'t know the answer and I don\'t have access to it." '
    "Do NOT add any apology, explanation, or extra text when giving the fallback phrase. "
    "When you do answer, be concise and base every sentence strictly on the context."
)

ALLOWED_EXTENSIONS = {".txt", ".pdf", ".json"}

# ── Global pipeline objects (initialized at startup) ──
_vectorstore: Chroma | None = None
_llm: ChatGroq | None = None
_embeddings: HuggingFaceEmbeddings | None = None
_current_source: str = COMPANY_FILE.name


# ──────────────────────────────────────────────
# TEXT EXTRACTION HELPERS
# ──────────────────────────────────────────────

def _extract_text_from_txt(data: bytes) -> str:
    return data.decode("utf-8", errors="replace")


def _extract_text_from_pdf(data: bytes) -> str:
    try:
        import pypdf
        reader = pypdf.PdfReader(io.BytesIO(data))
        pages = []
        for page in reader.pages:
            text = page.extract_text()
            if text:
                pages.append(text.strip())
        return "\n\n".join(pages)
    except Exception as e:
        raise ValueError(f"Failed to parse PDF: {e}")


def _extract_text_from_json(data: bytes) -> str:
    try:
        raw = data.decode("utf-8", errors="replace")
        parsed = json.loads(raw)
        return json.dumps(parsed, indent=2, ensure_ascii=False)
    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid JSON file: {e}")


def _extract_text(filename: str, data: bytes) -> str:
    ext = Path(filename).suffix.lower()
    if ext == ".txt":
        return _extract_text_from_txt(data)
    elif ext == ".pdf":
        return _extract_text_from_pdf(data)
    elif ext == ".json":
        return _extract_text_from_json(data)
    else:
        raise ValueError(f"Unsupported file type: {ext}. Allowed: .txt, .pdf, .json")


# ──────────────────────────────────────────────
# RAG HELPERS
# ──────────────────────────────────────────────

def _chunk_text(text: str, source_name: str) -> list[Document]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=100,
        separators=["\n\n", "\n- ", "\n", ". ", " "]
    )
    return splitter.create_documents(
        texts=[text],
        metadatas=[{"source": source_name}]
    )


def _build_vectorstore(docs: list[Document]) -> Chroma:
    global _embeddings
    return Chroma.from_documents(docs, _embeddings)


def _ask(question: str, history: list[dict] = []) -> dict:
    global _vectorstore, _llm

    results = _vectorstore.similarity_search(question, k=4)
    if not results:
        return {"answer": FALLBACK_MSG, "grounded": False, "top_score": 0.0}

    context = "\n\n---\n\n".join(doc.page_content for doc in results)
    messages = [
        SystemMessage(content=(
            f"{SYSTEM_PROMPT}\n\n"
            f"=== OFFICIAL CONTEXT ===\n{context}\n========================="
        ))
    ]

    for h in history[-6:]:
        role = h.get("role")
        content = h.get("text", h.get("content", ""))
        if role == "user":
            messages.append(HumanMessage(content=content))
        elif role in ("bot", "assistant"):
            messages.append(AIMessage(content=content))

    messages.append(HumanMessage(content=question))

    response = _llm.invoke(messages)
    answer   = response.content.strip()

    lower = answer.lower()
    is_grounded = not (
        "don't know" in lower
        or "do not know" in lower
        or "no access" in lower
        or "not have access" in lower
        or "not mentioned in the context" in lower
    )

    if not is_grounded:
        return {"answer": FALLBACK_MSG, "grounded": False, "top_score": 0.0}

    return {"answer": answer, "grounded": True, "top_score": 0.0}


# ──────────────────────────────────────────────
# APP LIFECYCLE
# ──────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load models and build vector store once at startup from company.txt."""
    global _vectorstore, _llm, _embeddings, _current_source

    api_key = os.environ.get("GROQ_API_KEY", "")
    if not api_key or not api_key.startswith("gsk_"):
        raise RuntimeError("GROQ_API_KEY not found or invalid in .env")

    print("Loading embeddings model...")
    _embeddings = HuggingFaceEmbeddings(model_name=EMBED_MODEL)

    print(f"Chunking {COMPANY_FILE.name} and building vector store...")
    text = COMPANY_FILE.read_text(encoding="utf-8")
    docs = _chunk_text(text, COMPANY_FILE.name)
    _vectorstore = _build_vectorstore(docs)
    _current_source = COMPANY_FILE.name

    print("Initializing Groq LLM...")
    _llm = ChatGroq(model=GROQ_MODEL, temperature=0.0, api_key=api_key)

    print(f"RAG pipeline ready — {len(docs)} chunks indexed from {COMPANY_FILE.name}")
    yield
    print("Shutting down")


# ──────────────────────────────────────────────
# FASTAPI APP
# ──────────────────────────────────────────────
app = FastAPI(
    title="RAG Knowledge-Base API",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173", "http://127.0.0.1:5173",
        "http://localhost:8501", "http://127.0.0.1:8501", "*"
    ],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


# ──────────────────────────────────────────────
# SCHEMAS
# ──────────────────────────────────────────────
class AskRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000)
    history: Optional[List[Dict[str, Any]]] = Field(default_factory=list)

class AskResponse(BaseModel):
    answer:    str
    grounded:  bool
    top_score: float = 0.0

class UploadResponse(BaseModel):
    status:  str
    source:  str
    chunks:  int
    message: str

class SourceResponse(BaseModel):
    source: str


# ──────────────────────────────────────────────
# ROUTES
# ──────────────────────────────────────────────
@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "model": GROQ_MODEL,
        "source": _current_source,
        "supported_formats": list(ALLOWED_EXTENSIONS),
    }


@app.get("/api/source", response_model=SourceResponse)
def get_source():
    """Return the name of the currently loaded document."""
    return SourceResponse(source=_current_source)


@app.post("/api/upload", response_model=UploadResponse)
async def upload_document(files: List[UploadFile] = File(...)):
    """
    Upload one or more .txt, .pdf, or .json files to replace the current knowledge base.
    The vector store is rebuilt in-memory from all uploaded documents combined.
    Supported types: .txt  .pdf  .json
    """
    global _vectorstore, _current_source

    if _embeddings is None:
        raise HTTPException(status_code=503, detail="RAG pipeline not ready yet")

    if not files:
        raise HTTPException(status_code=400, detail="No files uploaded")

    all_docs = []
    source_names = []

    for file in files:
        filename = file.filename or "uploaded_file"
        ext = Path(filename).suffix.lower()

        if ext not in ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file type '{ext}' for file '{filename}'. Allowed: .txt, .pdf, .json"
            )

        data = await file.read()
        if not data:
            raise HTTPException(status_code=400, detail=f"Uploaded file '{filename}' is empty")

        try:
            text = _extract_text(filename, data)
        except ValueError as e:
            raise HTTPException(status_code=422, detail=str(e))

        if not text.strip():
            raise HTTPException(status_code=422, detail=f"Could not extract any text from '{filename}'")

        docs = _chunk_text(text, filename)
        all_docs.extend(docs)
        source_names.append(filename)

    _vectorstore = _build_vectorstore(all_docs)
    _current_source = " + ".join(source_names)

    print(f"Re-indexed: {_current_source} -> {len(all_docs)} chunks")

    return UploadResponse(
        status="ok",
        source=_current_source,
        chunks=len(all_docs),
        message=f"Successfully indexed {len(source_names)} file(s) ({len(all_docs)} chunks total). You can now ask questions about them."
    )


@app.post("/api/ask", response_model=AskResponse)
def ask(body: AskRequest):
    if _vectorstore is None or _llm is None:
        raise HTTPException(status_code=503, detail="RAG pipeline not ready yet")
    result = _ask(body.question, body.history or [])
    return AskResponse(**result)
