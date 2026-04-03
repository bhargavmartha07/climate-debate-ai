import os
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from typing import List, Optional
from dotenv import load_dotenv
from core.rag_service import RAGService
from agents.debater import DebaterAgent
from datetime import datetime

load_dotenv()

app = FastAPI(title="AI Climate Debate Simulator")

# Load configuration
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://ollama:11434")
LLM_MODEL_NAME = os.getenv("LLM_MODEL_NAME", "llama3:8b")

# Initialize RAG Service
rag_service = RAGService(ollama_base_url=OLLAMA_BASE_URL, model_name=LLM_MODEL_NAME)

# Initialize Agents
agents = {
    "USA": DebaterAgent("USA", OLLAMA_BASE_URL, LLM_MODEL_NAME, rag_service),
    "EU": DebaterAgent("EU", OLLAMA_BASE_URL, LLM_MODEL_NAME, rag_service),
    "China": DebaterAgent("China", OLLAMA_BASE_URL, LLM_MODEL_NAME, rag_service)
}

# Request/Response Models
class DebateRequest(BaseModel):
    topic: str = Field(..., example="Transitioning to a net-zero carbon economy by 2050")
    rounds: int = Field(..., ge=1, le=5)

class DebateMessage(BaseModel):
    round: int
    agent: str
    message: str
    stance: str
    timestamp: str

class DebateResponse(BaseModel):
    messages: List[DebateMessage]

# Endpoints
@app.get("/health")
async def health_check():
    return {"status": "ok"}

@app.get("/policies/{country_code}")
async def get_policy(country_code: str):
    policy = rag_service.get_policy_document(country_code)
    if not policy:
        raise HTTPException(status_code=404, detail=f"Policy for {country_code} not found")
    return policy

@app.post("/debate/start", response_model=DebateResponse)
async def start_debate(request: DebateRequest):
    # State management: In-memory for this simple exercise
    history = []
    
    for r in range(1, request.rounds + 1):
        print(f"--- Round {r} ---")
        # Order: USA -> EU -> China
        for country in ["USA", "EU", "China"]:
            print(f"Agent {country} is generating response...")
            agent = agents[country]
            response = await agent.generate_response(request.topic, r, history)
            history.append(response)
            print(f"Agent {country} complete.")
    
    return {"messages": history}

# Serve static files
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
async def read_root():
    return FileResponse("static/index.html")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)