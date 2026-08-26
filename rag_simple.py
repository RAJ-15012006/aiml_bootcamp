"""
rag_simple.py
=============
A minimal, clean RAG pipeline built with LangChain + LangGraph.
Easy to read and explain step-by-step.

PIPELINE (5 steps):
  Step 1 → LOAD      : Read the .txt file into raw text
  Step 2 → CHUNK     : Split text into overlapping chunks
  Step 3 → EMBED     : Convert each chunk into a token embedding vector
  Step 4 → RETRIEVE  : Find top-K most relevant chunks for the question
  Step 5 → GENERATE  : Send context + question to Groq LLM → get answer

Libraries used:
  LangChain    — text splitting, embeddings wrapper, Chroma wrapper, Groq LLM wrapper
  LangGraph    — connects the 5 steps as a stateful graph (pipeline)
  ChromaDB     — in-memory vector database (stores embeddings, does similarity search)
  HuggingFace  — sentence-transformer model (all-MiniLM-L6-v2) for token embeddings
  Groq API     — fast LLM inference (LLaMA / compound model)
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import TypedDict

from dotenv import load_dotenv

# ── LangChain ──────────────────────────────────────────────────────────────
from langchain_text_splitters import RecursiveCharacterTextSplitter   # STEP 2
from langchain_huggingface import HuggingFaceEmbeddings               # STEP 3
from langchain_chroma import Chroma                                    # STEP 3 + 4
from langchain_groq import ChatGroq                                    # STEP 5
from langchain_core.documents import Document
from langchain_core.messages import SystemMessage, HumanMessage

# ── LangGraph ──────────────────────────────────────────────────────────────
from langgraph.graph import StateGraph, END                            # Pipeline graph

load_dotenv()

# ──────────────────────────────────────────────
# CONFIG
# ──────────────────────────────────────────────
TXT_FILE   = Path(__file__).parent / "company.txt"   # default knowledge base
EMBED_MODEL = "all-MiniLM-L6-v2"                    # local HuggingFace embedding model
GROQ_MODEL  = os.environ.get("GROQ_MODEL", "groq/compound")
CHUNK_SIZE  = 500     # characters per chunk
CHUNK_OVERLAP = 100   # overlap between consecutive chunks
TOP_K       = 4       # how many chunks to retrieve per question

FALLBACK = "I don't know about this. I do not have access to it."

SYSTEM_PROMPT = (
    "You are a knowledge-base assistant. "
    "Answer ONLY using the context below. "
    "If the answer is not in the context, reply with exactly: "
    f'"{FALLBACK}" — nothing else.'
)


# ──────────────────────────────────────────────
# LANGGRAPH STATE
# Shared data that flows through every node
# ──────────────────────────────────────────────
class RAGState(TypedDict):
    # Inputs
    txt_path: str          # path to the .txt file
    question: str          # user's question

    # Intermediate values (filled by pipeline nodes)
    raw_text:    str                  # Step 1 output: full file content
    chunks:      list[Document]       # Step 2 output: list of text chunks
    vectorstore: object               # Step 3 output: Chroma vector store
    context:     str                  # Step 4 output: top-K chunks joined

    # Final output
    answer: str                       # Step 5 output: LLM answer


# ──────────────────────────────────────────────
# STEP 1 — LOAD
# Read the .txt file into raw text
# ──────────────────────────────────────────────
def step1_load(state: RAGState) -> RAGState:
    print("\n[Step 1] Loading .txt file…")
    path = Path(state["txt_path"])
    raw_text = path.read_text(encoding="utf-8")
    print(f"         Loaded {len(raw_text)} characters from '{path.name}'")
    return {**state, "raw_text": raw_text}


# ──────────────────────────────────────────────
# STEP 2 — CHUNK
# Split raw text into overlapping chunks
# Why overlap? So facts at chunk boundaries aren't lost
# ──────────────────────────────────────────────
def step2_chunk(state: RAGState) -> RAGState:
    print("\n[Step 2] Chunking text…")
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=["\n\n", "\n- ", "\n", ". ", " "],  # split at natural boundaries
    )
    chunks = splitter.create_documents(
        texts=[state["raw_text"]],
        metadatas=[{"source": Path(state["txt_path"]).name}],
    )
    print(f"         Created {len(chunks)} chunks  "
          f"(size={CHUNK_SIZE}, overlap={CHUNK_OVERLAP})")
    return {**state, "chunks": chunks}


# ──────────────────────────────────────────────
# STEP 3 — EMBED  →  VECTOR DATABASE
# Convert each chunk into a numeric vector (embedding)
# Store all vectors in Chroma (in-memory vector database)
# ──────────────────────────────────────────────
def step3_embed(state: RAGState) -> RAGState:
    print("\n[Step 3] Embedding chunks → building Chroma vector store…")

    # Token embedding model: maps text → 384-dimensional float vector
    # The model runs LOCALLY (no API call)
    embeddings = HuggingFaceEmbeddings(model_name=EMBED_MODEL)

    # Chroma stores all (chunk, vector) pairs in RAM
    # It also supports cosine similarity search
    vectorstore = Chroma.from_documents(state["chunks"], embeddings)

    print(f"         Embedded {len(state['chunks'])} chunks with '{EMBED_MODEL}'")
    print(f"         Vector store ready (in-memory Chroma)")
    return {**state, "vectorstore": vectorstore}


# ──────────────────────────────────────────────
# STEP 4 — RETRIEVE  (top-K chunks)
# Embed the question and find the TOP_K most similar chunks
# ──────────────────────────────────────────────
def step4_retrieve(state: RAGState) -> RAGState:
    print(f"\n[Step 4] Retrieving top-{TOP_K} chunks for: '{state['question']}'")

    # similarity_search embeds the question and finds the nearest vectors
    results: list[Document] = state["vectorstore"].similarity_search(
        state["question"], k=TOP_K
    )

    # Join the retrieved chunks into a single context string
    context = "\n\n---\n\n".join(doc.page_content for doc in results)

    print(f"         Retrieved {len(results)} chunks as context")
    return {**state, "context": context}


# ──────────────────────────────────────────────
# STEP 5 — GENERATE
# Send [system prompt + context + question] to the LLM → get answer
# ──────────────────────────────────────────────
def step5_generate(state: RAGState) -> RAGState:
    print("\n[Step 5] Generating answer with Groq LLM…")

    api_key = os.environ.get("GROQ_API_KEY", "")
    if not api_key:
        return {**state, "answer": "[ERROR] GROQ_API_KEY not set in .env"}

    llm = ChatGroq(model=GROQ_MODEL, temperature=0.0, api_key=api_key)

    messages = [
        SystemMessage(content=f"{SYSTEM_PROMPT}\n\nCONTEXT:\n{state['context']}"),
        HumanMessage(content=state["question"]),
    ]

    response = llm.invoke(messages)
    answer = response.content.strip()

    # Grounding check: if LLM says it doesn't know, use exact fallback phrase
    low = answer.lower()
    if any(p in low for p in ["don't know", "do not know", "no access", "not have access"]):
        answer = FALLBACK

    print(f"         Answer: {answer[:80]}{'…' if len(answer) > 80 else ''}")
    return {**state, "answer": answer}


# ──────────────────────────────────────────────
# BUILD THE LANGGRAPH PIPELINE
# Connect the 5 steps as a directed graph:
#   load → chunk → embed → retrieve → generate → END
# ──────────────────────────────────────────────
def build_rag_graph() -> StateGraph:
    """
    LangGraph turns the 5 steps into a stateful directed graph.
    Each node receives the full RAGState and returns updated state.
    """
    graph = StateGraph(RAGState)

    # Register each step as a named graph node
    graph.add_node("load",     step1_load)
    graph.add_node("chunk",    step2_chunk)
    graph.add_node("embed",    step3_embed)
    graph.add_node("retrieve", step4_retrieve)
    graph.add_node("generate", step5_generate)

    # Define the execution order (edges)
    graph.set_entry_point("load")          # start here
    graph.add_edge("load",     "chunk")
    graph.add_edge("chunk",    "embed")
    graph.add_edge("embed",    "retrieve")
    graph.add_edge("retrieve", "generate")
    graph.add_edge("generate", END)        # END = finish

    return graph.compile()


# ──────────────────────────────────────────────
# MAIN — INTERACTIVE LOOP
# ──────────────────────────────────────────────
def main():
    import sys
    load_dotenv(override=True)

    # Accept optional file argument
    txt_path = sys.argv[1] if len(sys.argv) > 1 else str(TXT_FILE)

    print("=" * 55)
    print("  Simple RAG  —  LangChain + LangGraph")
    print("=" * 55)
    print(f"  File    : {txt_path}")
    print(f"  Embed   : {EMBED_MODEL}  (local, no API)")
    print(f"  LLM     : {GROQ_MODEL}  (Groq API)")
    print(f"  Chunk   : size={CHUNK_SIZE}, overlap={CHUNK_OVERLAP}")
    print(f"  Top-K   : {TOP_K} chunks retrieved per question")
    print("=" * 55)

    # Build the graph once
    rag_graph = build_rag_graph()

    # Pre-run Steps 1-3 (load, chunk, embed) to build the vector store
    # so they don't run again on every question
    print("\nBuilding knowledge base…")
    init_state = rag_graph.invoke({
        "txt_path": txt_path,
        "question": "__init__",  # dummy question for init
        "raw_text": "", "chunks": [], "vectorstore": None,
        "context": "", "answer": "",
    })
    # Extract the vectorstore from the initialized state
    vectorstore = init_state["vectorstore"]
    print("\n✅  Knowledge base ready. Type your question. ('exit' to quit)\n")

    # For subsequent questions, only run retrieve + generate
    quick_graph = StateGraph(RAGState)
    quick_graph.add_node("retrieve", step4_retrieve)
    quick_graph.add_node("generate", step5_generate)
    quick_graph.set_entry_point("retrieve")
    quick_graph.add_edge("retrieve", "generate")
    quick_graph.add_edge("generate", END)
    quick_pipeline = quick_graph.compile()

    while True:
        try:
            q = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break

        if not q:
            continue
        if q.lower() in ("exit", "quit"):
            print("Goodbye!")
            break

        result = quick_pipeline.invoke({
            "txt_path": txt_path,
            "question": q,
            "raw_text": init_state["raw_text"],
            "chunks": init_state["chunks"],
            "vectorstore": vectorstore,
            "context": "",
            "answer": "",
        })

        print(f"\nAssistant: {result['answer']}\n")


if __name__ == "__main__":
    main()
