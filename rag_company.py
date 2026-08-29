"""
rag_company.py
==============
A strictly-grounded RAG (Retrieval-Augmented Generation) system
that answers questions ONLY from company.txt.

Two-layer grounding guard:
  1. Similarity score threshold  – if the best retrieved chunk scores
     below SCORE_THRESHOLD, we return the fallback message immediately
     without calling the LLM at all.
  2. Strict LLM system prompt    – the LLM is explicitly forbidden from
     using its own training knowledge. The Groq API is used solely for
     sentence formatting / rephrasing of retrieved context.

Fallback message for out-of-scope questions:
  "I don't know about this. I do not have access to it."
"""

from __future__ import annotations

import io
import json
import os
import warnings
from pathlib import Path

from dotenv import load_dotenv
from langchain_core.documents import Document
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage

warnings.filterwarnings("ignore")

# ──────────────────────────────────────────────
# CONFIG
# ──────────────────────────────────────────────
COMPANY_FILE   = Path(__file__).parent / "company.txt"
EMBED_MODEL    = "all-MiniLM-L6-v2"
GROQ_MODEL     = os.environ.get("GROQ_MODEL", "groq/compound")
TOP_K          = 5           # number of chunks to retrieve
SCORE_THRESHOLD = 0.30       # cosine similarity; below this → fallback
CHUNK_SIZE      = 300        # characters per chunk
CHUNK_OVERLAP   = 60         # overlap between chunks

FALLBACK_MSG = "I don't know the answer and I don't have access to it."

# System prompt: strictly grounded, no external knowledge
SYSTEM_PROMPT = (
    "You are a company knowledge-base assistant. "
    "Your ONLY data source is the context passages provided below. "
    "You MUST NOT use any knowledge from your training data or the internet. "
    "If the answer cannot be found in the provided context, respond with EXACTLY this phrase "
    "and nothing else: \"I don't know the answer and I don't have access to it.\" "
    "Do NOT add any apology, explanation, or extra text when giving the fallback phrase. "
    "When you do answer, be concise and base every sentence strictly on the context."
)


# ──────────────────────────────────────────────
# 1. LOAD & CHUNK company.txt
# ──────────────────────────────────────────────
def load_and_chunk(file_path: Path) -> list[Document]:
    """
    Reads company.txt and splits it into overlapping character-level chunks.
    Overlapping chunks ensure that sentences/facts that span a boundary
    are still fully captured during retrieval.
    """
    text = file_path.read_text(encoding="utf-8")
    docs = []
    start = 0
    chunk_id = 0
    while start < len(text):
        end = min(start + CHUNK_SIZE, len(text))
        chunk_text = text[start:end].strip()
        if chunk_text:
            docs.append(Document(
                page_content=chunk_text,
                metadata={"source": file_path.name, "chunk_id": chunk_id}
            ))
        start += CHUNK_SIZE - CHUNK_OVERLAP
        chunk_id += 1
    return docs


def load_and_chunk_any(file_path: Path) -> list[Document]:
    """
    Multi-format loader: reads .txt, .pdf, or .json and returns Document chunks.

    - .txt  : read as plain text
    - .pdf  : extract page-by-page using pypdf
    - .json : parse and pretty-dump to string context

    Falls back to load_and_chunk() for .txt files for backwards compatibility.
    """
    ext = file_path.suffix.lower()

    if ext == ".txt":
        return load_and_chunk(file_path)

    elif ext == ".pdf":
        try:
            import pypdf
            reader = pypdf.PdfReader(str(file_path))
            pages = []
            for page in reader.pages:
                text = page.extract_text()
                if text:
                    pages.append(text.strip())
            raw_text = "\n\n".join(pages)
        except Exception as e:
            raise RuntimeError(f"Failed to parse PDF '{file_path.name}': {e}")

    elif ext == ".json":
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                parsed = json.load(f)
            raw_text = json.dumps(parsed, indent=2, ensure_ascii=False)
        except json.JSONDecodeError as e:
            raise RuntimeError(f"Invalid JSON '{file_path.name}': {e}")

    else:
        raise ValueError(f"Unsupported file type: {ext}. Supported: .txt, .pdf, .json")

    # Chunk the extracted text
    docs = []
    start = 0
    chunk_id = 0
    while start < len(raw_text):
        end = min(start + CHUNK_SIZE, len(raw_text))
        chunk_text = raw_text[start:end].strip()
        if chunk_text:
            docs.append(Document(
                page_content=chunk_text,
                metadata={"source": file_path.name, "chunk_id": chunk_id}
            ))
        start += CHUNK_SIZE - CHUNK_OVERLAP
        chunk_id += 1
    return docs


# ──────────────────────────────────────────────
# 2. BUILD VECTOR STORE
# ──────────────────────────────────────────────
def build_vectorstore(docs: list[Document]) -> Chroma:
    """Creates a Chroma in-memory vector store from the document chunks."""
    embeddings = HuggingFaceEmbeddings(model_name=EMBED_MODEL)
    vectorstore = Chroma.from_documents(docs, embeddings)
    return vectorstore


# ──────────────────────────────────────────────
# 3. INITIALIZE GROQ LLM
# ──────────────────────────────────────────────
def build_llm(api_key: str) -> ChatGroq:
    """
    Initialises the Groq LLM.
    The API is used ONLY to format retrieved text into clean sentences.
    """
    return ChatGroq(
        model=GROQ_MODEL,
        temperature=0.0,   # deterministic – no creative hallucination
        api_key=api_key,
    )


# ──────────────────────────────────────────────
# 4. ASK RAG  (two-layer grounding guard)
# ──────────────────────────────────────────────
def ask_rag(question: str, vectorstore: Chroma, llm: ChatGroq) -> dict:
    """
    Retrieves relevant chunks and answers the question strictly from context.

    Returns a dict with keys:
      answer      – the final answer string
      grounded    – True if answered from context, False if fallback
      top_score   – the highest similarity score from retrieval
      sources     – list of chunk metadata dicts
    """
    # --- Layer 1: retrieve with scores ---
    results = vectorstore.similarity_search_with_relevance_scores(
        question, k=TOP_K
    )

    if not results:
        return {"answer": FALLBACK_MSG, "grounded": False, "top_score": 0.0, "sources": []}

    top_score = results[0][1]  # highest cosine similarity score

    # --- Layer 1 guard: score threshold ---
    if top_score < SCORE_THRESHOLD:
        return {
            "answer": FALLBACK_MSG,
            "grounded": False,
            "top_score": top_score,
            "sources": []
        }

    # Build context string from retrieved chunks
    context = "\n\n---\n\n".join(doc.page_content for doc, _ in results)
    sources  = [doc.metadata for doc, _ in results]

    # --- Layer 2: strict LLM prompt ---
    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=(
            f"Context:\n{context}\n\n"
            f"Question: {question}"
        ))
    ]

    response = llm.invoke(messages)
    answer = response.content.strip()

    # Normalise: if LLM replied with any variant of "I don't know", use exact fallback
    lower = answer.lower()
    if ("don't know" in lower or "do not know" in lower
            or "no access" in lower or "not have access" in lower):
        return {"answer": FALLBACK_MSG, "grounded": False, "top_score": top_score, "sources": sources}

    return {"answer": answer, "grounded": True, "top_score": top_score, "sources": sources}


# ──────────────────────────────────────────────
# 5. INTERACTIVE LOOP
# ──────────────────────────────────────────────
def main():
    import sys
    load_dotenv(override=True)
    api_key = os.environ.get("GROQ_API_KEY", "")

    if not api_key or not api_key.startswith("gsk_"):
        print("[ERROR] GROQ_API_KEY not found or invalid in .env file.")
        return

    # Accept one or more file arguments: python rag_company.py file1.pdf file2.txt file3.json
    if len(sys.argv) > 1:
        target_files = []
        for arg in sys.argv[1:]:
            p = Path(arg)
            if not p.exists():
                print(f"[ERROR] File not found: {p}")
                return
            target_files.append(p)
    else:
        target_files = [COMPANY_FILE]

    source_label = " + ".join(f.name for f in target_files)

    print("=" * 60)
    print(f"  RAG Knowledge-Base  (source: {source_label})")
    print("=" * 60)
    print("Loading documents and building vector store …", flush=True)

    all_docs = []
    for tf in target_files:
        docs = load_and_chunk_any(tf)
        all_docs.extend(docs)
        print(f"  ✓  {len(docs)} chunks from {tf.name}")

    vectorstore = build_vectorstore(all_docs)
    llm = build_llm(api_key)

    print(f"✓  {len(all_docs)} total chunks indexed from {len(target_files)} file(s)")
    print("✓  Vector store ready (embedding model: all-MiniLM-L6-v2)")
    print(f"✓  Groq LLM ready (model: {GROQ_MODEL})")
    print("\nType your question. Type 'exit' or 'quit' to stop.\n")

    while True:
        try:
            question = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break

        if not question:
            continue
        if question.lower() in ("exit", "quit"):
            print("Goodbye!")
            break

        result = ask_rag(question, vectorstore, llm)

        print(f"\nAssistant: {result['answer']}")
        if result["grounded"]:
            print(f"  [Source: {source_label} | top similarity score: {result['top_score']:.3f}]")
        print()


if __name__ == "__main__":
    main()
