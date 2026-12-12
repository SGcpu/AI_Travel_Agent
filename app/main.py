from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from app.core.config import settings
from app.core.agent import train_agent
from fastapi.middleware.cors import CORSMiddleware
import json
import time
from fastapi.responses import StreamingResponse

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ChatRequest(BaseModel):
    message: str
    session_id: str


def _extract_text(content) -> str:
    """Normalize LLM message/chunk content (str or Gemini block list) to plain text."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(
            block.get("text", "")
            for block in content
            if isinstance(block, dict) and block.get("type") == "text"
        )
    return str(content or "")

@app.get("/health")
async def health_check():
    return {"status": "healthy", "config": "loaded"}

@app.post("/api/chat")
async def chat_with_agent(payload: ChatRequest):
    try:
        config = {"configurable": {"thread_id": payload.session_id}, "recursion_limit": 10}
        
        # Run directly in the main event loop to avoid Crawlee/Playwright event loop lock issues
        output = await train_agent.ainvoke(
            {"messages": [{"role": "user", "content": payload.message}]},
            config=config
        )
        
        final_response = _extract_text(output["messages"][-1].content)
        
        return {
            "session_id": payload.session_id,
            "response": final_response
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/chat/stream")
async def stream_chat_with_agent(payload: ChatRequest):
    """Stream agent tokens and tool-execution events via Server-Sent Events (SSE)."""
    config = {
        "configurable": {"thread_id": payload.session_id},
        "recursion_limit": 10,
    }

    async def event_generator():
        start_time = time.perf_counter()
        first_token_logged = False

        try:
            async for event in train_agent.astream_events(
                {"messages": [{"role": "user", "content": payload.message}]},
                config=config,
                version="v2",
            ):
                kind = event["event"]

                if kind == "on_chat_model_stream":
                    chunk = event["data"]["chunk"]
                    token = _extract_text(chunk.content)
                    if token:
                        if not first_token_logged:
                            ttft_ms = (time.perf_counter() - start_time) * 1000
                            print(f"[TTFT] session={payload.session_id} ttft={ttft_ms:.1f}ms")
                            first_token_logged = True
                        yield f"data: {json.dumps({'type': 'token', 'content': token})}\n\n"

                elif kind == "on_tool_start":
                    yield f"data: {json.dumps({'type': 'tool_start', 'tool': event['name']})}\n\n"

                elif kind == "on_tool_end":
                    yield f"data: {json.dumps({'type': 'tool_end', 'tool': event['name']})}\n\n"

            yield f"data: {json.dumps({'type': 'done'})}\n\n"

        except Exception as exc:
            yield f"data: {json.dumps({'type': 'error', 'detail': str(exc)})}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")