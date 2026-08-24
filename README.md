# ⚡ Acme Enterprise Solutions — 3D UI 3.0 & RAG Knowledge Hub

A fully-grounded AI-driven enterprise knowledge system and 3D web application powered by **LangChain**, **ChromaDB**, **Groq**, and **Streamlit** / **React Three Fiber**.

---

## 🌟 Features

- **Strict Grounding**: Answers questions **only** from [`company.txt`](company.txt). Out-of-scope questions return:
  > *"I don't know about this. I do not have access to it."*
- **Two-Layer Grounding Guard**:
  1. *Layer 1 (Semantic Score Threshold)*: Rejects queries with low semantic relevance before reaching the LLM.
  2. *Layer 2 (Strict Prompting)*: LLM is strictly restricted from using outside world knowledge.
- **Multi-Interface Support**:
  - **Streamlit Web App** (`app.py`): Ready for **1-click cloud deployment**.
  - **3D UI 3.0 Web App** (`frontend/` + `backend/`): React + Three.js floating particle field & glassmorphic cards.
  - **CLI Assistant** (`rag_company.py`): Fast interactive command-line loop.
  - **Jupyter Notebook** (`RAG1.ipynb`): Step-by-step pipeline breakdown & automated test suite.

---

## 🚀 1-Click Streamlit Cloud Deployment

1. Fork or push this repository to GitHub: `https://github.com/RAJ-15012006/aiml_bootcamp`
2. Go to **[share.streamlit.io](https://share.streamlit.io)**
3. Click **"New App"** and select:
   - **Repository**: `RAJ-15012006/aiml_bootcamp`
   - **Branch**: `main`
   - **Main file path**: `app.py`
4. Under **"Advanced settings" -> "Secrets"**, add your Groq API Key:
   ```toml
   GROQ_API_KEY = "gsk_your_groq_api_key_here"
   ```
5. Click **"Deploy!"** 🎉 — You will get a single live URL to share!

---

## 💻 Local Setup & Running

### 1. Install Dependencies
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure Environment
Create a `.env` file:
```env
GROQ_API_KEY=gsk_your_groq_api_key_here
```

### 3. Run Streamlit App
```bash
streamlit run app.py
```
Open **`http://localhost:8501`** in your browser.

---

## 📂 Repository Structure

```
├── app.py              # Streamlit Web App (1-click Cloud deployable)
├── company.txt         # Official Company Knowledge Base
├── rag_company.py      # Standalone RAG CLI Script
├── RAG1.ipynb          # Jupyter Notebook Pipeline & Tests
├── backend/            # FastAPI RAG Server
│   └── server.py
├── frontend/           # Vite + React + Three.js 3D Website
│   └── src/
├── requirements.txt    # Deployment dependencies
└── start.sh            # Local full-stack launcher
```
