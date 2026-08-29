from __future__ import annotations

import io
import json
import os
import warnings
from pathlib import Path
from typing import List, Dict, Any, Optional

import streamlit as st
from dotenv import load_dotenv
from langchain_core.documents import Document
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage

warnings.filterwarnings("ignore")

# ──────────────────────────────────────────────
# CONFIG & CONSTANTS
# ──────────────────────────────────────────────
BASE_DIR = Path(__file__).parent
COMPANY_FILE = BASE_DIR / "company.txt"
EMBED_MODEL = "all-MiniLM-L6-v2"
DEFAULT_GROQ_MODEL = "groq/compound"
SCORE_THRESHOLD = 0.30
CHUNK_SIZE = 300
CHUNK_OVERLAP = 60

FALLBACK_MSG = "I don't know the answer and I don't have access to it."

SYSTEM_PROMPT = (
    "You are a company knowledge-base assistant for Acme Enterprise Solutions. "
    "Your ONLY data source is the context passages provided below. "
    "You MUST NOT use any knowledge from your training data or the internet. "
    "If the answer cannot be found in the provided context, respond with EXACTLY this phrase "
    "and nothing else: \"I don't know the answer and I don't have access to it.\" "
    "Do NOT add any apology, explanation, or extra text when giving the fallback phrase. "
    "When you do answer, be concise and base every sentence strictly on the context."
)


# ──────────────────────────────────────────────
# MULTI-FORMAT TEXT EXTRACTION
# ──────────────────────────────────────────────
def extract_text_from_file(uploaded_file) -> str:
    """
    Extract raw text from an uploaded Streamlit file object.
    Supports: .txt, .pdf, .json
    """
    filename = uploaded_file.name
    ext = Path(filename).suffix.lower()
    data = uploaded_file.read()

    if ext == ".txt":
        return data.decode("utf-8", errors="replace")

    elif ext == ".pdf":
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
            st.error(f"Failed to parse PDF: {e}")
            return ""

    elif ext == ".json":
        try:
            parsed = json.loads(data.decode("utf-8", errors="replace"))
            return json.dumps(parsed, indent=2, ensure_ascii=False)
        except json.JSONDecodeError as e:
            st.error(f"Invalid JSON: {e}")
            return ""

    else:
        st.error(f"Unsupported file type: {ext}")
        return ""

# ──────────────────────────────────────────────
# PAGE CONFIG & CUSTOM UI 3.0 CSS
# ──────────────────────────────────────────────
st.set_page_config(
    page_title="Acme Enterprise Solutions — AI Hub",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
  @import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@300;400;600;700&family=Inter:wght@300;400;500;600&display=swap');

  /* Global background & fonts */
  .stApp {
      background: radial-gradient(ellipse 80% 60% at 20% 30%, rgba(0, 100, 200, 0.15) 0%, transparent 60%),
                  radial-gradient(ellipse 60% 50% at 80% 70%, rgba(139, 92, 246, 0.12) 0%, transparent 60%),
                  #050510;
      color: #e2e8f0;
      font-family: 'Space Grotesk', 'Inter', sans-serif;
  }

  /* Glassmorphic cards */
  .glass-card {
      background: rgba(255, 255, 255, 0.04);
      backdrop-filter: blur(16px);
      -webkit-backdrop-filter: blur(16px);
      border: 1px solid rgba(255, 255, 255, 0.08);
      border-radius: 16px;
      padding: 24px;
      margin-bottom: 16px;
      box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.37);
      transition: transform 0.2s ease, border-color 0.2s ease;
  }
  .glass-card:hover {
      transform: translateY(-2px);
      border-color: rgba(0, 212, 255, 0.3);
  }

  /* Gradient text */
  .gradient-title {
      background: linear-gradient(135deg, #00d4ff 0%, #8b5cf6 50%, #06ffd4 100%);
      -webkit-background-clip: text;
      -webkit-text-fill-color: transparent;
      font-weight: 800;
      font-size: 2.8rem;
      line-height: 1.2;
      margin-bottom: 8px;
  }

  .gradient-sub {
      background: linear-gradient(135deg, #00d4ff, #8b5cf6);
      -webkit-background-clip: text;
      -webkit-text-fill-color: transparent;
      font-weight: 700;
  }

  /* Neon badges */
  .badge-neon {
      display: inline-block;
      padding: 4px 12px;
      border-radius: 20px;
      font-size: 0.75rem;
      font-weight: 700;
      letter-spacing: 0.08em;
      text-transform: uppercase;
      background: rgba(0, 212, 255, 0.12);
      border: 1px solid rgba(0, 212, 255, 0.35);
      color: #00d4ff;
      margin-bottom: 12px;
  }

  .stat-box {
      background: rgba(255, 255, 255, 0.03);
      border: 1px solid rgba(255, 255, 255, 0.06);
      border-radius: 12px;
      padding: 16px;
      text-align: center;
  }
  .stat-num {
      font-size: 1.8rem;
      font-weight: 800;
      color: #00d4ff;
  }
  .stat-lbl {
      font-size: 0.8rem;
      color: #94a3b8;
      text-transform: uppercase;
      letter-spacing: 0.05em;
  }

  /* Chat styling */
  .stChatMessage {
      background: rgba(255, 255, 255, 0.03) !important;
      border: 1px solid rgba(255, 255, 255, 0.07) !important;
      border-radius: 14px !important;
  }
</style>
""", unsafe_allow_html=True)


# ──────────────────────────────────────────────
# API KEY RESOLUTION
# ──────────────────────────────────────────────
load_dotenv(BASE_DIR / ".env", override=True)

def get_api_key() -> str:
    # 1. Streamlit Secrets (for Cloud deployment)
    try:
        if "GROQ_API_KEY" in st.secrets:
            return st.secrets["GROQ_API_KEY"]
    except Exception:
        pass

    # 2. Environment variables (.env)
    env_key = os.environ.get("GROQ_API_KEY", "")
    if env_key and env_key.startswith("gsk_"):
        return env_key

    # 3. Session state (user typed in sidebar)
    return st.session_state.get("user_groq_key", "")


# ──────────────────────────────────────────────
# RAG PIPELINE (CACHED WITH RECURSIVE CHUNKING)
# ──────────────────────────────────────────────
@st.cache_resource(show_spinner="⚡ Indexing knowledge base...")
def init_vectorstore(file_content: str, source_name: str):
    docs: List[Document] = []
    try:
        from langchain_text_splitters import RecursiveCharacterTextSplitter
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=500,
            chunk_overlap=100,
            separators=["\n\n", "\n- ", "\n", ". ", " "]
        )
        docs = splitter.create_documents(
            texts=[file_content],
            metadatas=[{"source": source_name}]
        )
    except Exception:
        # Fallback split
        sections = [s.strip() for s in file_content.split("\n\n") if s.strip() and not s.strip().startswith("===")]
        docs = [
            Document(page_content=s, metadata={"source": source_name, "section_id": i})
            for i, s in enumerate(sections)
        ]

    embeddings = HuggingFaceEmbeddings(model_name=EMBED_MODEL)
    vectorstore = Chroma.from_documents(docs, embeddings)
    return vectorstore, len(docs)


def query_rag(
    question: str,
    vectorstore: Chroma,
    api_key: str,
    model_name: str,
    chat_history: list[dict]
) -> dict:
    # Retrieve top 4 relevant chunks WITH scores for Layer 1 guard
    scored_results = vectorstore.similarity_search_with_relevance_scores(question, k=4)
    if not scored_results:
        return {"answer": FALLBACK_MSG, "grounded": False}

    # Layer 1: Score threshold guard — skip LLM if nothing is relevant
    top_score = scored_results[0][1]
    if top_score < SCORE_THRESHOLD:
        return {"answer": FALLBACK_MSG, "grounded": False}

    context = "\n\n---\n\n".join(doc.page_content for doc, _ in scored_results)

    # Build messages with System prompt + Context + History + New Question
    messages = [
        SystemMessage(content=(
            f"{SYSTEM_PROMPT}\n\n"
            f"=== OFFICIAL CONTEXT ===\n{context}\n========================="
        ))
    ]

    # Include recent conversation turns (last 6 messages) for multi-turn awareness
    for h in chat_history[-6:]:
        if h["role"] == "user":
            messages.append(HumanMessage(content=h["content"]))
        elif h["role"] == "assistant" and not h["content"].startswith("👋"):
            # Strip the source footer badge from history message if present
            clean_content = h["content"].split("\n\n---")[0]
            messages.append(AIMessage(content=clean_content))

    messages.append(HumanMessage(content=question))

    try:
        llm = ChatGroq(model=model_name, temperature=0.0, api_key=api_key)
        response = llm.invoke(messages)
        answer = response.content.strip()
    except Exception as e:
        err_msg = str(e).lower()
        if "rate_limit" in err_msg or "rate limit" in err_msg or "429" in err_msg:
            return {
                "answer": "⏳ Rate limit reached. The Groq API free tier has a request limit. Please wait a minute and try again.",
                "grounded": False
            }
        return {
            "answer": f"⚠️ An error occurred while contacting the AI: {e}",
            "grounded": False
        }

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
# SIDEBAR
# ──────────────────────────────────────────────
with st.sidebar:
    st.markdown('<span class="badge-neon">Acme Enterprise</span>', unsafe_allow_html=True)
    st.title("⚡ Control Panel")

    current_key = get_api_key()
    if not current_key or not current_key.startswith("gsk_"):
        st.warning("⚠️ Enter your Groq API Key to chat:")
        input_key = st.text_input("Groq API Key", type="password", placeholder="gsk_...")
        if input_key:
            st.session_state["user_groq_key"] = input_key
            st.rerun()
    else:
        st.success("✅ Groq API Key active")

    model_option = st.selectbox(
        "AI Model",
        ["groq/compound", "openai/gpt-oss-120b", "openai/gpt-oss-20b", "qwen/qwen3.6-27b"],
        index=0
    )

    st.markdown("---")
    st.markdown("### 📥 Import Documents")
    st.caption("Accepted: `.txt` · `.pdf` · `.json` — upload up to 3 files at once")

    # Multi-format, multi-file uploader
    uploaded_files = st.file_uploader(
        "Upload documents",
        type=["txt", "pdf", "json"],
        accept_multiple_files=True,
        help="Upload one or more .txt, .pdf, or .json files to use as the knowledge base."
    )

    if uploaded_files:
        all_texts = []
        source_names = []
        for uf in uploaded_files:
            fname = uf.name
            ext = Path(fname).suffix.lower()
            ext_label = {"txt": "📄 TXT", "pdf": "📕 PDF", "json": "🗂 JSON"}.get(ext.lstrip("."), ext.upper())
            with st.spinner(f"Extracting text from {ext_label} `{fname}`..."):
                text = extract_text_from_file(uf)
            if text:
                all_texts.append(text)
                source_names.append(fname)
                st.success(f"{ext_label} loaded: `{fname}`")
            else:
                st.error(f"Could not extract text from `{fname}`. Skipped.")

        if all_texts:
            file_content = "\n\n".join(all_texts)
            source_name = " + ".join(source_names)
        else:
            source_name = COMPANY_FILE.name
            file_content = COMPANY_FILE.read_text(encoding="utf-8") if COMPANY_FILE.exists() else ""
    else:
        source_name = COMPANY_FILE.name
        file_content = COMPANY_FILE.read_text(encoding="utf-8") if COMPANY_FILE.exists() else ""

    with st.expander(f"View `{source_name}` content"):
        st.text(file_content[:3000] + ("..." if len(file_content) > 3000 else ""))

    st.markdown("---")
    if st.button("🧹 Clear Chat History"):
        st.session_state["messages"] = []
        st.rerun()


# ──────────────────────────────────────────────
# MAIN UI
# ──────────────────────────────────────────────
if not file_content:
    st.error("No knowledge base content available.")
    st.stop()

vectorstore, num_chunks = init_vectorstore(file_content, source_name)

# Hero Header
st.markdown('<span class="badge-neon">✦ Enterprise AI & Cybersecurity Hub ✦</span>', unsafe_allow_html=True)
st.markdown('<h1 class="gradient-title">Acme Enterprise Solutions</h1>', unsafe_allow_html=True)
st.markdown(
    '<p style="color: #94a3b8; font-size: 1.15rem; max-width: 800px; margin-bottom: 24px;">'
    'Accelerating intelligent decision-making through secure, scalable cloud-native analytics, '
    'cybersecurity management, and AI-driven automation platforms.'
    '</p>',
    unsafe_allow_html=True
)

# Statistics Row
c1, c2, c3, c4 = st.columns(4)
with c1:
    st.markdown('<div class="stat-box"><div class="stat-num">500+</div><div class="stat-lbl">Enterprise Clients</div></div>', unsafe_allow_html=True)
with c2:
    st.markdown('<div class="stat-box"><div class="stat-num">2018</div><div class="stat-lbl">Year Founded</div></div>', unsafe_allow_html=True)
with c3:
    st.markdown('<div class="stat-box"><div class="stat-num">99.9%</div><div class="stat-lbl">Platform Uptime</div></div>', unsafe_allow_html=True)
with c4:
    st.markdown(f'<div class="stat-box"><div class="stat-num">{num_chunks}</div><div class="stat-lbl">Indexed Chunks</div></div>', unsafe_allow_html=True)

st.markdown("<br/>", unsafe_allow_html=True)

# Tabs
tab_chat, tab_products, tab_policies = st.tabs(["💬 AI Knowledge Assistant", "📦 Core Products", "📋 Company Policies"])

# ── TAB 1: AI Chat ──
with tab_chat:
    st.markdown("### Ask Acme Assistant")
    st.caption("Ask anything about products, remote expense policies, working hours, or security requirements. Context history is remembered across questions!")

    # Initialize messages
    if "messages" not in st.session_state:
        st.session_state["messages"] = [
            {
                "role": "assistant",
                "content": "👋 Hello! I am the **Acme Enterprise Solutions AI Assistant**.\n\n"
                           "I can answer questions regarding Acme's products, remote work stipends, PTO, and security protocols based strictly on our official knowledge base.\n\n"
                           "How can I assist you today?"
            }
        ]

    # Display chat messages
    for msg in st.session_state["messages"]:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    # Chat input (always open & ready for next questions)
    if prompt := st.chat_input("Ask a question about the document..."):
        active_key = get_api_key()
        if not active_key or not active_key.startswith("gsk_"):
            st.error("Please provide a valid Groq API Key in the left sidebar to start chatting.")
        else:
            # Append user message
            st.session_state["messages"].append({"role": "user", "content": prompt})
            with st.chat_message("user"):
                st.markdown(prompt)

            # Query RAG with conversational history
            with st.chat_message("assistant"):
                with st.spinner("Searching knowledge base..."):
                    result = query_rag(
                        prompt,
                        vectorstore,
                        active_key,
                        model_option,
                        st.session_state["messages"]
                    )
                    answer = result["answer"]
                    if result["grounded"]:
                        badge = f"\n\n---\n*`Source: {source_name}`*"
                        final_response = answer + badge
                    else:
                        badge = "\n\n---\n*🔒 `Query outside company knowledge base`*"
                        final_response = answer + badge

                    st.markdown(final_response)
                    st.session_state["messages"].append({"role": "assistant", "content": final_response})


# ── TAB 2: Core Products ──
with tab_products:
    p1, p2, p3 = st.columns(3)
    with p1:
        st.markdown("""
        <div class="glass-card">
            <h3 class="gradient-sub">Acme DataPulse</h3>
            <p style="color: #94a3b8; font-size: 0.9rem;">Real-Time Anomaly Detection</p>
            <p style="font-size: 0.95rem;">A real-time data streaming platform built for high-throughput anomaly detection across massive enterprise telemetry feeds.</p>
            <span class="badge-neon">Streaming</span> <span class="badge-neon">Analytics</span>
        </div>
        """, unsafe_allow_html=True)
    with p2:
        st.markdown("""
        <div class="glass-card">
            <h3 class="gradient-sub">Acme ShieldX</h3>
            <p style="color: #94a3b8; font-size: 0.9rem;">SOAR Security Platform</p>
            <p style="font-size: 0.95rem;">Enterprise security orchestration, automation, and response (SOAR) solution to mitigate cyber threats in real time.</p>
            <span class="badge-neon">Cybersecurity</span> <span class="badge-neon">SOAR</span>
        </div>
        """, unsafe_allow_html=True)
    with p3:
        st.markdown("""
        <div class="glass-card">
            <h3 class="gradient-sub">Acme AI Studio</h3>
            <p style="color: #94a3b8; font-size: 0.9rem;">Low-Code RAG & Agent Platform</p>
            <p style="font-size: 0.95rem;">A low-code platform for deploying custom enterprise RAG pipelines and autonomous LLM agents with high governance.</p>
            <span class="badge-neon">LLMs</span> <span class="badge-neon">RAG</span>
        </div>
        """, unsafe_allow_html=True)


# ── TAB 3: Company Policies ──
with tab_policies:
    with st.expander("🏠 Remote Work & Expense Policy", expanded=True):
        st.markdown("""
        - **Home Office Stipend**: Full-time remote employees receive a **one-time setup stipend of up to $1,200** for ergonomic desks, chairs, and monitors.
        - **Internet Reimbursement**: Monthly internet reimbursement of **$80**, submitted by the 5th of each month via Concur.
        - **Receipt Requirements**: All corporate receipts exceeding **$25** must be uploaded to Concur for manager approval.
        """)

    with st.expander("⏰ Working Hours & Paid Time Off (PTO)", expanded=False):
        st.markdown("""
        - **Core Working Hours**: Standard core hours are **10:00 AM to 4:00 PM** local time.
        - **PTO**: Full-time employees accrue **20 days of Paid Time Off** per calendar year (up to 5 unused days roll over).
        - **Parental Leave**: 16 weeks fully paid for primary caregivers, 8 weeks for secondary caregivers.
        """)

    with st.expander("🔐 Cybersecurity & VPN Compliance", expanded=False):
        st.markdown("""
        - **MFA Policy**: Multi-Factor Authentication is mandatory using hardware keys or authenticator apps (**SMS 2FA prohibited**).
        - **Passwords**: Minimum **16 characters**, expiring every **90 days**.
        - **Remote VPN**: Enterprise **WireGuard VPN** with active endpoint verification is required for corporate access.
        """)
