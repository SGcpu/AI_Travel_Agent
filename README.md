# 🚆✈️ TrackMind — Multi-Domain AI Travel Agent

An intelligent, full-stack AI travel assistant for **Indian Railways**, **Live Flight Tracking**, and **Air India Policy Q&A**. Built with LangGraph domain routing, Gemini, Playwright web scraping, async Aviationstack integration, and a **Corrective RAG (CRAG)** pipeline over official Air India policy PDFs.

---

## 🌟 Features

- **Indian Railways Live Tracking & Schedules:** Real-time running status, delays, routes, platforms, and arrival/departure times via Crawlee + Playwright.
- **Live Flight & Airport Lookup:** Async Aviationstack client with `MOCK_AVIATIONSTACK=true` fixture mode (protecting free-tier quota) and TTL caching.
- **Air India Policy Corrective RAG (CRAG):**
  - Table-aware PDF parsing (`pdfplumber`) over Conditions of Carriage, General Booking/Fare Rules, and Hand Baggage Policy.
  - **Hybrid Search:** Dense vector search (ChromaDB + `all-MiniLM-L6-v2`) + Sparse lexical search (`BM25Okapi`) fused via **Reciprocal Rank Fusion (RRF)**.
  - **Cross-Encoder Reranking & CRAG:** Grades retrieved chunks (`correct` / `ambiguous` / `incorrect`), strips noisy chunks, rewrites shorthand queries, falls back to Tavily web search for out-of-PDF travel queries, and abstains on off-topic prompts.
  - **Verifiable Citations:** Answers cite `[source_file, Page X]` or web URLs.
- **LangGraph Domain Routing & SSE Streaming:** `StateGraph` scopes tools per domain (`railways` / `aviation` / `all`), persists conversation state via `MemorySaver`, and streams tokens + tool events over `POST /api/chat/stream` with TTFT logging.
- **Modern Control-Room UI (Next.js):** Obsidian Pro dark theme, clickable Solari split-flap departure board, inline mode chips (`Auto`, `Flight`, `Train`, `Policy`), live tool-execution pills, Stop-generating button, and a Live Watchlist sidebar.

---

## 🛠️ Technology Stack

### Backend
- **Framework:** FastAPI + Uvicorn (`run.py`, `app/main.py`)
- **Agent & Orchestration:** LangGraph (`StateGraph`, `MemorySaver`, `ToolNode`) & LangChain
- **LLM:** Google Gemini (`gemini-3.5-flash-lite` via `langchain-google-genai`)
- **RAG & CRAG:** `pdfplumber`, ChromaDB (`langchain-chroma`), HuggingFace (`all-MiniLM-L6-v2`), `rank-bm25`, `sentence-transformers` (`cross-encoder/ms-marco-MiniLM-L-6-v2`)
- **External Data & Search:** Crawlee (`PlaywrightCrawler`), `httpx` (Aviationstack), Tavily (`tavily-python`)
- **Caching & Validation:** `diskcache` (`TravelCacheManager` with tiered TTLs) + Pydantic v2

### Frontend
- **Primary UI:** Next.js 16, React 19, TypeScript, Tailwind CSS v4, `react-markdown` (`frontend/`)
- **Fallback UI:** Streamlit (`ui.py`)

---

## 🚀 Getting Started

### Prerequisites
- Python 3.12+
- Node.js 18+ (for the Next.js frontend)

### 1. Environment Variables
Create a `.env` file in the project root:
```env
GEMINI_API_KEY=your_gemini_api_key
TAVILY_API_KEY=your_tavily_api_key
SCRAPE_INFO_URL=https://your-train-info-source/

# Optional: Aviationstack (defaults to MOCK_AVIATIONSTACK=true to protect 100 req/mo quota)
AVIATIONSTACK_API_KEY=your_aviationstack_key
MOCK_AVIATIONSTACK=true
```

### 2. Backend Setup & RAG Ingestion
```bash
# Install Python dependencies
pip install -r requirements.txt

# Build ChromaDB + BM25 indexes from data/air_india_pdfs/
python -m app.rag.ingest

# Run the backend (Crucial for Windows + Playwright compatibility)
python run.py
```
*Note: `run.py` sets `WindowsProactorEventLoopPolicy` and runs Uvicorn with `reload=False, loop="none"` so Playwright can spawn Chromium subprocesses on Windows without socket/event-loop errors.*

### 3. Frontend Setup
In a new terminal:
```bash
cd frontend
npm install
npm run dev
```
Open **`http://localhost:3000`** in your browser. *(Or run the Streamlit fallback with `streamlit run ui.py`.)*

---

## 📡 API Endpoints

- `GET /health` — Health check
- `POST /api/chat` — Standard JSON chat (`{ "message": str, "session_id": str }`)
- `POST /api/chat/stream` — Server-Sent Events (SSE) stream emitting `token`, `tool_start`, `tool_end`, `done`, and `error` events

---

## 📁 Project Structure

```text
AI-Travel-Agent/
├── app/
│   ├── cache/cache.py              # TravelCacheManager (diskcache with TTL tiers)
│   ├── clients/aviationstack.py    # Async httpx Aviationstack client + mock mode
│   ├── core/
│   │   ├── agent.py                # LangGraph StateGraph (router -> agent <-> tools)
│   │   └── config.py               # Settings & Gemini LLM initialization
│   ├── crawlee/                    # Playwright scrapers for Indian Railways
│   ├── rag/
│   │   ├── ingest.py               # Table-aware PDF parser + Chroma & BM25 builder
│   │   ├── retriever.py            # Hybrid (Dense + BM25 RRF) + Cross-Encoder reranker
│   │   └── crag.py                 # Corrective RAG (grading, rewrite, web fallback)
│   ├── schemas/                    # Pydantic v2 contracts (flight.py, rag.py)
│   ├── tools/                      # LangChain tools (tools.py, flight_tools.py, policy_tools.py)
│   └── main.py                     # FastAPI app & SSE streaming endpoint
├── data/air_india_pdfs/            # Official Air India policy PDFs
├── tests/fixtures/                 # Mock Aviationstack JSON fixtures
├── frontend/                       # Next.js TrackMind UI
├── ui.py                           # Streamlit fallback UI
└── run.py                          # Windows-safe Uvicorn launcher
```
