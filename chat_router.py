import os
import traceback
from pathlib import Path
from dotenv import load_dotenv
from fastapi import APIRouter
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel
from google import genai
from google.genai import types
from database import get_connection

BASE_DIR = Path(__file__).resolve().parent
ENV_PATH = BASE_DIR / "fastapi-gemini-chatbot" / ".env"

load_dotenv(dotenv_path=ENV_PATH, override=True)

api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
if not api_key:
    raise RuntimeError(f"API key not found in {ENV_PATH}. Check the variable name inside .env!")

router = APIRouter(tags=["AI Chatbot"])
client = genai.Client(api_key=api_key, http_options={"api_version": "v1beta"})


# ========================================
# GEMINI DATABASE TOOLS (WITH SAFE ERROR HANDLING)
# ========================================

def get_all_employees_from_db() -> dict:
    """Fetches all employees (id, name, age, salary, desig) from the MySQL employees table."""
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT id, name, age, CAST(salary AS DOUBLE) AS salary, desig FROM employees")
        rows = cursor.fetchall()
        cursor.close()
        conn.close()
        return {"count": len(rows), "employees": rows}
    except Exception as e:
        return {"database_error": str(e)}


def search_employees_by_name(name: str) -> dict:
    """Searches for employees whose name matches or contains the given search string."""
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT id, name, age, CAST(salary AS DOUBLE) AS salary, desig FROM employees WHERE LOWER(name) LIKE %s",
            (f"%{name.strip().lower()}%",),
        )
        rows = cursor.fetchall()
        cursor.close()
        conn.close()
        return {"count": len(rows), "employees": rows}
    except Exception as e:
        return {"database_error": str(e)}


def get_employees_by_designation(desig: str) -> dict:
    """Fetches all employees matching a specific job designation (e.g., Manager, Developer)."""
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT id, name, age, CAST(salary AS DOUBLE) AS salary, desig FROM employees WHERE LOWER(desig) LIKE %s",
            (f"%{desig.strip().lower()}%",),
        )
        rows = cursor.fetchall()
        cursor.close()
        conn.close()
        return {"count": len(rows), "employees": rows}
    except Exception as e:
        return {"database_error": str(e)}


def get_employee_by_id(emp_id: int) -> dict:
    """Fetches a single employee record by their numeric ID."""
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT id, name, age, CAST(salary AS DOUBLE) AS salary, desig FROM employees WHERE id = %s",
            (emp_id,),
        )
        row = cursor.fetchone()
        cursor.close()
        conn.close()
        return row or {"error": f"No employee found with ID {emp_id}"}
    except Exception as e:
        return {"database_error": str(e)}


MODEL_ID = "gemini-2.5-flash"
SYSTEM_INSTRUCTION = (
    "You are a helpful, concise, and friendly Employee Portal AI assistant with direct read access "
    "to the company's MySQL employee database. Always use the provided database tools to look up "
    "real-time employee records when answering questions about staff, salaries, ages, or designations. "
    "If a tool returns a database_error, explain the error clearly to the user."
)


def create_chat_session():
    return client.chats.create(
        model=MODEL_ID,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_INSTRUCTION,
            temperature=0.3,
            tools=[
                get_all_employees_from_db,
                search_employees_by_name,
                get_employees_by_designation,
                get_employee_by_id,
            ],
        ),
    )


chat = create_chat_session()
CHATBOT_HTML = BASE_DIR / "fastapi-gemini-chatbot" / "static" / "index.html"


class ChatRequest(BaseModel):
    message: str


class ChatResponse(BaseModel):
    reply: str


@router.get("/chatbot-ui", include_in_schema=False)
async def get_chatbot_ui():
    if not CHATBOT_HTML.is_file():
        return JSONResponse(status_code=404, content={"detail": "Chatbot UI file not found."})
    return FileResponse(CHATBOT_HTML)


@router.post("/chat", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest):
    global chat
    if not request.message.strip():
        return JSONResponse(status_code=400, content={"detail": "Message cannot be empty."})

    try:
        response = chat.send_message(request.message)
        return ChatResponse(reply=response.text or "No response generated.")
    except Exception as e:
        traceback.print_exc()  # Prints full error in your VS Code terminal
        chat = create_chat_session()  # Reset session so future messages don't stay stuck
        return JSONResponse(status_code=500, content={"detail": str(e)})