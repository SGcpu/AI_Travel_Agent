# 🚆 AI Travel Agent for Indian Railways

An intelligent, full-stack AI assistant designed to provide accurate train schedules, route information, and real-time live running status for Indian Railways. The project uses an LLM-powered agent to parse user requests, fetch real-time data via web scraping, and present the information in a clean, modern UI.

## 🌟 Features
- **Real-Time Tracking:** Get live running status, delays, and current station for any train.
- **Train Schedules:** Look up routes, distances, platforms, and expected arrival/departure times.
- **Conversational AI:** Ask questions naturally (e.g., "Where is train 12270 right now?" or "Show me the route for 11301").
- **Modern UI:** A clean, responsive Next.js frontend with dark mode support and sleek chat bubbles.

## 🛠️ Technology Stack
### Backend
- **Framework:** FastAPI
- **AI Agent:** LangChain & LangGraph
- **Web Scraping:** Crawlee (Playwright) for dynamic data extraction
- **Language:** Python 3.12+

### Frontend
- **Framework:** Next.js (React)
- **Styling:** Tailwind CSS v4
- **Icons:** Lucide React
- **Markdown:** React Markdown for rich text rendering

---

## 🚀 Getting Started

### Prerequisites
- Python 3.12 or higher
- Node.js (for the Next.js frontend)

### 1. Backend Setup
Navigate to the root directory and set up your Python environment:
```bash
# Install dependencies
pip install -r requirements.txt

# Create a .env file and add your API keys (e.g., TAVILY_API_KEY, LLM keys, SCRAPE_INFO_URL)
# Run the backend using the custom runner (Crucial for Windows + Playwright compatibility)
python run.py
```
*Note: The `run.py` script ensures that Uvicorn uses the `ProactorEventLoop`, which is required for Playwright to spawn Chromium subprocesses on Windows without crashing.*

### 2. Frontend Setup
Open a new terminal, navigate to the `frontend` folder, and start the development server:
```bash
cd frontend

# Install dependencies
npm install

# Start the Next.js frontend
npm run dev
```

### 3. Usage
Once both servers are running:
1. Open your browser and navigate to `http://localhost:3000`.
2. Start chatting with your AI Travel Agent!

## 🔧 Architecture Highlights
- **Agentic Workflows:** Uses LangChain tools to decide whether to query the train schedule database, scrape live status, or search the web for missing information.
- **Intelligent Caching:** The backend caches train schedules to reduce redundant scraping and improve response times.
- **Windows Subprocess Handling:** Specifically optimized to handle `asyncio` event loop policies to allow Uvicorn and Playwright to run harmoniously on Windows.
