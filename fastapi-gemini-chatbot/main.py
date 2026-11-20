from pathlib import Path
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from google import genai
from google.genai import types

load_dotenv()

client = genai.Client(http_options={"api_version": "v1beta"})

app = FastAPI(title="Gemini AI Chatbot")

MODEL_ID = "gemini-2.5-flash"
SYSTEM_INSTRUCTION = "You are a helpful, concise, and friendly AI assistant."

chat = client.chats.create(
    model=MODEL_ID,
    config=types.GenerateContentConfig(
        system_instruction=SYSTEM_INSTRUCTION,
        temperature=0.7,
    ),
)

# Resolve static/index.html relative to main.py so it always works regardless of current folder
BASE_DIR = Path(__file__).resolve().parent
INDEX_FILE = BASE_DIR / "static" / "index.html"


class ChatRequest(BaseModel):
    message: str


class ChatResponse(BaseModel):
    reply: str


@app.get("/")
async def homepage():
    """Serves the chatbot directly on the homepage."""
    return FileResponse(INDEX_FILE)


@app.post("/chat", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest):
    """Handles chat messages directly from the homepage."""
    if not request.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty.")

    try:
        response = chat.send_message(request.message)
        return ChatResponse(reply=response.text)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))