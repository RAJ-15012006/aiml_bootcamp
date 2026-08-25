"""
backend/server.py
=================
FastAPI server that exposes the RAG pipeline as a REST API.

Endpoints:
  POST /api/ask   { "question": "..." }
                  → { "answer": "...", "grounded": bool }

  GET  /api/health → { "status": "ok" }

The RAG pipeline is initialized ONCE on startup (expensive model loading
happens only at boot time, not per request).
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Optional, List, Dict, Any
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

# ── Make sure the project root is on sys.path so we can import rag_company ──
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
# CONFIG  (mirrors rag_company.py)
# ──────────────────────────────────────────────
COMPANY_FILE    = ROOT / "company.txt"
EMBED_MODEL     = "all-MiniLM-L6-v2"
GROQ_MODEL      = os.environ.get("GROQ_MODEL", "groq/compound")

FALLBACK_MSG = "I don't know about this. I do not have access to it."

SYSTEM_PROMPT = (
    "You are a company knowledge-base assistant for Acme Enterprise Solutions. "
    "Your ONLY data source is the context passages provided below and the conversation history. "
    "You MUST NOT use any knowledge from outside the context. "
    "If the answer cannot be found in the provided context, respond with EXACTLY this phrase "
    "and nothing else: \"I don't know about this. I do not have access to it.\" "
    "Do NOT add any apology, explanation, or extra text when giving the fallback phrase. "
    "When you do answer, be concise and base every sentence strictly on the context."
)

# ── Global pipeline objects (initialized at startup) ──
_vectorstore: Chroma | None = None
_llm: ChatGroq | None = None


# ──────────────────────────────────────────────
# RAG HELPERS
# ──────────────────────────────────────────────
def _load_and_chunk(path: Path) -> list[Document]:
    raw_text = path.read_text(encoding="utf-8")
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=100,
        separators=["\n\n", "\n- ", "\n", ". ", " "]
    )
    return splitter.create_documents(
        texts=[raw_text],
        metadatas=[{"source": path.name}]
    )


def _ask(question: str, history: list[dict] = []) -> dict:
    global _vectorstore, _llm

    results = _vectorstore.similarity_search(question, k=4)
    if not results:
        return {"answer": FALLBACK_MSG, "grounded": False}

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
        elif role == "bot" or role == "assistant":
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
        return {"answer": FALLBACK_MSG, "grounded": False}

    return {"answer": answer, "grounded": True}


# ──────────────────────────────────────────────
# APP LIFECYCLE
# ──────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load models and build vector store once at startup."""
    global _vectorstore, _llm

    api_key = os.environ.get("GROQ_API_KEY", "")
    if not api_key or not api_key.startswith("gsk_"):
        raise RuntimeError("GROQ_API_KEY not found or invalid in .env")

    print("⏳  Loading embeddings model…")
    embeddings = HuggingFaceEmbeddings(model_name=EMBED_MODEL)

    print("⏳  Chunking company.txt and building vector store…")
    docs        = _load_and_chunk(COMPANY_FILE)
    _vectorstore = Chroma.from_documents(docs, embeddings)

    print("⏳  Initializing Groq LLM…")
    _llm = ChatGroq(model=GROQ_MODEL, temperature=0.0, api_key=api_key)

    print(f"✅  RAG pipeline ready — {len(docs)} chunks indexed from {COMPANY_FILE.name}")
    yield
    print("👋  Shutting down")


# ──────────────────────────────────────────────
# FASTAPI APP
# ──────────────────────────────────────────────
app = FastAPI(
    title="Acme Enterprise Solutions — AI API",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "*"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


# ──────────────────────────────────────────────
# SCHEMAS
# ──────────────────────────────────────────────
class AskRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=1000)
    history: Optional[List[Dict[str, Any]]] = Field(default_factory=list)

class AskResponse(BaseModel):
    answer:    str
    grounded:  bool
    top_score: float = 0.0


# ──────────────────────────────────────────────
# ROUTES
# ──────────────────────────────────────────────
@app.get("/api/health")
def health():
    return {"status": "ok", "model": GROQ_MODEL, "source": COMPANY_FILE.name}


@app.post("/api/ask", response_model=AskResponse)
def ask(body: AskRequest):
    if _vectorstore is None or _llm is None:
        raise HTTPException(status_code=503, detail="RAG pipeline not ready yet")
    result = _ask(body.question, body.history or [])
    return AskResponse(**result)
