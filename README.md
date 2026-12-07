# Creator Studio

An Apple.com-inspired **4-Agent Multi-User AI Content Workspace** built from scratch with **FastAPI**, **custom HTML/CSS/JS**, **Supabase PostgreSQL / SQLite**, **scikit-learn (TF-IDF + LogisticRegression + Ridge)**, **Google Gemini**, and the **OpenAI Responses API** — across Web, Native Desktop, and Mobile PWA/Capacitor.

## Features

- **Apple-inspired full website (`web/`):** Sticky frosted navbar, 60fps Canvas light-field hero, sticky scroll-scrubbed chapters, Bento grid, and glassmorphic Creator ID auth modal.
- **Per-user accounts (`core/auth.py`):** Sign up with a unique username, email and/or phone number, and password; log in with username, phone number, or email. All workspace data is isolated per user.
- **4-Agent Cooperating Pipeline (`core/agent.py` + `core/ml_pipeline.py`):** Agent 1 (Intent & NLP Classifier via TF-IDF + StandardScaler) → Agent 2 (Per-User Knowledge & Analytics Retriever) → Agent 3 (Content Strategist & Generator via Gemini/OpenAI tool-calling) → Agent 4 (Quality Reviewer & Decision Agent) with live execution trace visualization.
- **Content Studio & Chat Agent:** Generate Reel scripts, YouTube outlines, SEO captions, and weekly plans (auto-saved to Library); chat with tool-calling access and persistent chat history (`chat_messages`).
- **Desktop & Mobile:** Run `python desktop_app.py` for a native OS desktop window (`pywebview`), install as a Mobile PWA from Safari/Chrome, or build native iOS/Android packages via `mobile/`.

## Run locally

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # add GEMINI_API_KEY or OPENAI_API_KEY
uvicorn server:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000` in your browser.

## Launch Native Desktop App

```bash
pip install -r requirements-desktop.txt
python desktop_app.py
```

## Deploy to Render / Railway

This project includes `render.yaml` and `Procfile` for one-click FastAPI deployment (`uvicorn server:app --host 0.0.0.0 --port $PORT`). Set `GEMINI_API_KEY` (or `OPENAI_API_KEY`) in your host's environment variables.

*(A legacy Streamlit entry point remains in `app.py` if needed.)*

## Tests

```bash
python -m unittest discover -s tests -v
```
*(Runs 20 automated unit & API integration tests covering database CRUD, auth & multi-user isolation, provider routing, NLP/ML 70/20/10 metrics, and FastAPI endpoints.)*
