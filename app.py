import time
import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from models import ChatRequest, ChatResponse
from data_loader import store
from llm import orchestrate

logger = logging.getLogger(__name__)

LOGS_DIR = Path(__file__).parent / "logs"
LOGS_DIR.mkdir(exist_ok=True)


@asynccontextmanager
async def lifespan(app: FastAPI):
    store.load()
    yield


app = FastAPI(title="AI Visa Chatbot", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _save_log(request: ChatRequest, response: ChatResponse):
    """Save request/response pair to a log file."""
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
    entry = {
        "timestamp": timestamp,
        "request": request.model_dump(),
        "response": response.model_dump(),
    }
    log_file = LOGS_DIR / f"{timestamp}.json"
    log_file.write_text(json.dumps(entry, indent=2, default=str))

    # Also append to a single combined log
    combined = LOGS_DIR / "all_requests.jsonl"
    with open(combined, "a") as f:
        f.write(json.dumps(entry, default=str) + "\n")


@app.post("/vendor/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    start = time.time()
    try:
        result = await orchestrate(request.message, request.context)
        result.meta.latencyMs = int((time.time() - start) * 1000)
        _save_log(request, result)
        return result
    except Exception as e:
        logger.exception("Error processing chat request")
        latency = int((time.time() - start) * 1000)
        error_response = ChatResponse(
            answerText=f"Sorry, an error occurred while processing your request: {str(e)}",
            meta={"latencyMs": latency},
        )
        _save_log(request, error_response)
        return error_response
