import asyncio

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from app.core.config import settings
import concurrent.futures
from app.core.agent import train_agent

from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ChatRequest(BaseModel):
    message: str
    session_id: str

@app.get("/health")
async def health_check():
    return {"status": "healthy", "config": "loaded"}

import sys

@app.post("/api/chat")
async def chat_with_agent(payload: ChatRequest):
    try:
        config = {"configurable": {"thread_id": payload.session_id}}
        
        # Run directly in the main event loop to avoid Crawlee/Playwright event loop lock issues
        output = await train_agent.ainvoke(
            {"messages": [{"role": "user", "content": payload.message}]},
            config=config
        )
        
        final_response = output["messages"][-1].content
        
        return {
            "session_id": payload.session_id,
            "response": final_response
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
  