import asyncio

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from app.core.config import settings
import concurrent.futures
from app.core.agent import train_agent

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION
)

class ChatRequest(BaseModel):
    message: str
    session_id: str

@app.get("/health")
async def health_check():
    return {"status": "healthy", "config": "loaded"}

@app.post("/api/chat")
async def chat_with_agent(payload: ChatRequest):
    try:
        config = {"configurable": {"thread_id": payload.session_id}}
        
        # Run the agent in a separate thread
        with concurrent.futures.ThreadPoolExecutor() as executor:
            future = executor.submit(asyncio.run, train_agent.ainvoke(
                {"messages": [{"role": "user", "content": payload.message}]},
                config=config
            ))
            output = future.result()
        
        final_response = output["messages"][-1].content
        
        return {
            "session_id": payload.session_id,
            "response": final_response
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    
#└───────────────────────────────┴──────┘
# [crawlee.crawlers._playwright._playwright_crawler] INFO  Crawled 0/1 pages, 0 failed requests, desired concurrency 1.
# [asyncio] ERROR Task exception was never retrieved
# future: <Task finished name='Task-31' coro=<Connection.run() done, defined at C:\Users\siana\Desktop\Sian\Sian\A New Start\Python dev\AGENTS\GenAI\AI-Travel-Agent\.venv\Lib\site-packages\playwright\_impl\_connection.py:305> exception=NotImplementedError()>
#       Traceback (most recent call last):
#         File "C:\Users\siana\Desktop\Sian\Sian\A New Start\Python dev\AGENTS\GenAI\AI-Travel-Agent\.venv\Lib\site-packages\playwright\_impl\_connection.py", line 312, in run
#           await self._transport.connect()
#         File "C:\Users\siana\Desktop\Sian\Sian\A New Start\Python dev\AGENTS\GenAI\AI-Travel-Agent\.venv\Lib\site-packages\playwright\_impl\_transport.py", line 133, in connect
#           raise exc
#         File "C:\Users\siana\Desktop\Sian\Sian\A New Start\Python dev\AGENTS\GenAI\AI-Travel-Agent\.venv\Lib\site-packages\playwright\_impl\_transport.py", line 120, in connect
#           self._proc = await asyncio.create_subprocess_exec(
#                        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
#         File "C:\Users\siana\AppData\Roaming\uv\python\cpython-3.12.11-windows-x86_64-none\Lib\asyncio\subprocess.py", line 224, in create_subprocess_exec
#           transport, protocol = await loop.subprocess_exec(
#                                 ^^^^^^^^^^^^^^^^^^^^^^^^^^^
#         File "C:\Users\siana\AppData\Roaming\uv\python\cpython-3.12.11-windows-x86_64-none\Lib\asyncio\base_events.py", line 1756, in subprocess_exec
#           transport = await self._make_subprocess_transport(
#                       ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
#         File "C:\Users\siana\AppData\Roaming\uv\python\cpython-3.12.11-windows-x86_64-none\Lib\asyncio\base_events.py", line 528, in _make_subprocess_transport
#           raise NotImplementedError
#       NotImplementedError
# INFO:     127.0.0.1:64046 - "POST /api/chat? HTTP/1.1" 500 Internal Server Error

# whats this error? answer: The error message indicates that there is a NotImplementedError being raised when the code tries to create a subprocess using asyncio. This typically happens on platforms where the subprocess functionality is not fully supported or implemented, such as certain versions of Windows. The error occurs in the Playwright library when it attempts to launch a browser instance as part of the crawling process. To resolve this issue, you may need to ensure that you have the necessary dependencies installed and that you are using a compatible version of Python and Playwright. Additionally, running the application in an environment that supports subprocesses (like WSL on Windows or a Linux/Mac system) may help avoid this error.
# so how can i fix it? answer: To fix the NotImplementedError related to subprocesses on Windows, you can try the following steps:
# 1. Ensure you have the latest version of Playwright installed, as newer versions may have better support for Windows.
# 2. Make sure you have the necessary dependencies for Playwright, such as the appropriate browser binaries (Chromium, Firefox, WebKit) installed. You can use the command `playwright install` to install these browsers.
# 3. Consider running your application in a Windows Subsystem for Linux (WSL) environment, which provides better support for subprocesses and may resolve the issue.
# 4. If you are using an older version of Python, try upgrading to a newer version, as some versions have improved support for subprocesses on Windows.
# 5. If the issue persists, you may want to check the Playwright documentation or community forums for any specific workarounds or fixes related to Windows environments.   

# when i normally crawl while only running the file at that time it does work but when i run the whole app it gives this error. answer: The issue may be related to how the Playwright crawler is being invoked within the context of the FastAPI application. When you run the crawler independently, it may be using a different event loop or environment that allows subprocesses to work correctly. However, when integrated into the FastAPI app, there may be conflicts with the event loop or how subprocesses are managed. To address this, you can try running the crawler in a separate thread or process to isolate it from the main FastAPI event loop. Alternatively, you can look into using an asynchronous task queue like Celery to handle crawling tasks separately from the main application logic. This way, you can avoid issues with subprocesses and ensure that your crawler runs smoothly without affecting the responsiveness of your FastAPI app.
#ok so help me implement it in a separate thread. answer: To run the crawler in a separate thread within your FastAPI application, you can use the `concurrent.futures` module to execute the crawling function in a thread pool. Below is an example of how you can implement this:
# ```python
# go this error after ur update:
# {
#     "detail": "'coroutine' object is not subscriptable"
# }
# This error occurs because the `train_agent.ainvoke` method is an asynchronous coroutine, and you cannot directly call it in a synchronous context like a thread. To fix this, you can use `asyncio.run` to execute the coroutine within the thread. Here's how you can modify the code to run the crawler in a separate thread while properly handling the asynchronous nature of the agent invocation:
# ```python



