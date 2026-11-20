import os
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Depends
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from google import genai
from google.genai import types

from database import init_db, SessionLocal, ChatMessage, Device, Ticket
from tools import (
    list_all_devices,
    update_device_status,
    create_incident_ticket,
    list_open_tickets,
    add_device,
    delete_device,
    delete_ticket,
)

load_dotenv()
init_db()

app = FastAPI(title="Single-Agent DB Application")
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

SYSTEM_INSTRUCTIONS = """
You are an autonomous Operations & Inventory Agent backed by a SQLite database.
Use your tools to inspect devices, add or update devices, log incident tickets, and delete devices or tickets.

Rules:
1. Always inspect the database using `list_all_devices` before making assumptions about device state.
2. If a device is DEGRADED or OFFLINE and the user asks to remediate or report it, log an incident ticket using `create_incident_ticket`.
3. To add a new device, use `add_device` with its hostname, IP address, status, and CPU load. Convert a percentage like '100%' to the integer 100.
4. Only delete devices (`delete_device`) or tickets (`delete_ticket`) when the user explicitly asks for it.
5. Be concise, clear, and factual.
"""

AGENT_TOOLS = [
    list_all_devices,
    update_device_status,
    create_incident_ticket,
    list_open_tickets,
    add_device,
    delete_device,
    delete_ticket,
]


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


class ChatRequest(BaseModel):
    session_id: str = Field(default="session-1")
    prompt: str = Field(..., min_length=1)


@app.get("/")
def serve_ui():
    return FileResponse("static/index.html")


@app.get("/api/state/{session_id}")
def get_dashboard_state(session_id: str, db: Session = Depends(get_db)):
    """Returns chat history, devices, and tickets from SQLite for the frontend."""
    messages = (
        db.query(ChatMessage)
        .filter(ChatMessage.session_id == session_id)
        .order_by(ChatMessage.id.asc())
        .all()
    )
    devices = db.query(Device).all()
    tickets = db.query(Ticket).order_by(Ticket.id.desc()).all()

    return {
        "messages": [{"id": m.id, "role": m.role, "content": m.content} for m in messages],
        "devices": [
            {"hostname": d.hostname, "ip": d.ip_address, "status": d.status, "cpu": d.cpu_load}
            for d in devices
        ],
        "tickets": [
            {"code": t.ticket_code, "hostname": t.hostname, "issue": t.issue, "status": t.status}
            for t in tickets
        ],
    }


@app.delete("/api/devices/{hostname}")
def api_delete_device(hostname: str):
    result = delete_device(hostname)
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return result


@app.delete("/api/tickets/{ticket_code}")
def api_delete_ticket(ticket_code: str):
    result = delete_ticket(ticket_code)
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return result


@app.delete("/api/messages/{message_id}")
def delete_chat_message(message_id: int, db: Session = Depends(get_db)):
    message = db.get(ChatMessage, message_id)
    if not message:
        raise HTTPException(status_code=404, detail=f"Message {message_id} not found.")
    db.delete(message)
    db.commit()
    return {"deleted": True, "id": message_id}


@app.post("/api/chat")
def chat_with_agent(request: ChatRequest, db: Session = Depends(get_db)):
    if not os.getenv("GEMINI_API_KEY"):
        raise HTTPException(status_code=500, detail="GEMINI_API_KEY missing in .env")

    # 1. Save user message to SQLite
    user_msg = ChatMessage(session_id=request.session_id, role="user", content=request.prompt)
    db.add(user_msg)
    db.commit()

    # 2. Reconstruct conversation history from SQLite
    past_messages = (
        db.query(ChatMessage)
        .filter(ChatMessage.session_id == request.session_id)
        .order_by(ChatMessage.id.asc())
        .all()
    )
    contents = [
        types.Content(role=m.role, parts=[types.Part.from_text(text=m.content)])
        for m in past_messages
    ]

    try:
        # 3. Run Single-Agent ReAct loop with automatic tool execution
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTIONS,
                tools=AGENT_TOOLS,
                temperature=0.2,
            ),
        )
        reply_text = response.text or "Task executed."

        # 4. Save agent response to SQLite
        agent_msg = ChatMessage(session_id=request.session_id, role="model", content=reply_text)
        db.add(agent_msg)
        db.commit()

        return {"response": reply_text}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))