import sys
import asyncio
import uvicorn

if __name__ == "__main__":

    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    

    # Run Uvicorn programmatically, skipping its internal loop setup
    # CRITICAL: We MUST set reload=False. Using reload=True with ProactorEventLoop 
    # causes `OSError: [WinError 87]` on Windows sockets because of how child processes inherit them.
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=False, loop="none")
