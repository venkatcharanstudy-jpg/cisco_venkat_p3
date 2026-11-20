import os
import traceback
import uuid
from pathlib import Path
from typing import Dict, Optional

from dotenv import load_dotenv
from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import JSONResponse
from google import genai
from google.genai import types
from google.genai.errors import APIError
from pydantic import BaseModel
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError

import models
import rag_service
from database import SessionLocal

BASE_DIR = Path(__file__).resolve().parent.parent
# Reuses the API key from the existing fastapi-gemini-chatbot project so the key is stored in one place.
SHARED_ENV_PATH = BASE_DIR.parent / "fastapi-gemini-chatbot" / ".env"
load_dotenv(dotenv_path=SHARED_ENV_PATH, override=False)

api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
if not api_key:
    raise RuntimeError(
        f"Gemini API key not found. Set GEMINI_API_KEY or add it to {SHARED_ENV_PATH}."
    )

router = APIRouter(prefix="/chatbot", tags=["AI Chatbot"])
client = genai.Client(
    api_key=api_key,
    http_options=types.HttpOptions(
        timeout=30_000,  # milliseconds per request
        retry_options=types.HttpRetryOptions(attempts=1),  # the fallback model below is the retry
    ),
)

MODEL_ID = "gemini-3.8-flash"
FALLBACK_MODEL_ID = "gemini-3.1-flash-lite"
FALLBACK_STATUS_CODES = {429, 503, 504}
MAX_UPLOAD_BYTES = 10 * 1024 * 1024
SYSTEM_INSTRUCTION = (
    "You are a helpful, concise, and friendly assistant for the College Management System. "
    "You can look up, add, edit, and delete departments and students, and look up classes, using the provided tools. "
    "Always use the tools for questions about departments, students, or classes instead of guessing. "
    "To delete or edit a department or student, use the ID from a lookup tool first; only call a delete tool after the "
    "user has clearly confirmed that specific deletion. Users may also upload "
    "files or images; when excerpts from uploaded documents are included in a message, answer "
    "from them and mention the file name. If a tool returns an error, explain it clearly to the user."
)



# ========================================
# DATABASE TOOLS (called by Gemini)
# ========================================

def list_departments() -> dict:
    """Lists all departments with the number of students enrolled in each."""
    db = SessionLocal()
    try:
        rows = (
            db.query(models.Department.department_id, models.Department.department_name,
                     func.count(models.Student.student_id))
            .outerjoin(models.Student, models.Student.department_id == models.Department.department_id)
            .group_by(models.Department.department_id, models.Department.department_name)
            .all()
        )
        return {
            "count": len(rows),
            "departments": [
                {"department_id": d_id, "department_name": name, "student_count": total}
                for d_id, name, total in rows
            ],
        }
    except Exception as e:
        return {"database_error": str(e)}
    finally:
        db.close()


def search_students_by_name(name: str) -> dict:
    """Searches for students whose name contains the given text (case-insensitive)."""
    db = SessionLocal()
    try:
        rows = (
            db.query(models.Student)
            .filter(func.lower(models.Student.student_name).contains(name.strip().lower()))
            .all()
        )
        return {"count": len(rows), "students": [_student_dict(s) for s in rows]}
    except Exception as e:
        return {"database_error": str(e)}
    finally:
        db.close()


def list_students_in_department(department_name: str) -> dict:
    """Lists all students enrolled in the department whose name contains the given text."""
    db = SessionLocal()
    try:
        rows = (
            db.query(models.Student)
            .join(models.Department, models.Department.department_id == models.Student.department_id)
            .filter(func.lower(models.Department.department_name).contains(department_name.strip().lower()))
            .all()
        )
        return {"count": len(rows), "students": [_student_dict(s) for s in rows]}
    except Exception as e:
        return {"database_error": str(e)}
    finally:
        db.close()


def list_classes() -> dict:
    """Lists all classes with their department, class teacher and number of enrolled students."""
    return _class_query()


def search_classes_by_name(class_name: str) -> dict:
    """Searches for classes whose name contains the given text (case-insensitive)."""
    return _class_query(class_name)


def list_students_in_class(class_name: str) -> dict:
    """Lists all students enrolled in classes whose name contains the given text (case-insensitive)."""
    db = SessionLocal()
    try:
        rows = (
            db.query(models.Student)
            .join(models.Enrollment, models.Enrollment.student_id == models.Student.student_id)
            .join(models.ClassRoom, models.ClassRoom.class_id == models.Enrollment.class_id)
            .filter(func.lower(models.ClassRoom.class_name).contains(class_name.strip().lower()))
            .distinct()
            .order_by(models.Student.student_name)
            .all()
        )
        return {"count": len(rows), "students": [_student_dict(s) for s in rows]}
    except Exception as e:
        return {"database_error": str(e)}
    finally:
        db.close()


def add_department(department_name: str) -> dict:
    """Adds a new department. Department names must be unique (case-insensitive)."""
    name = department_name.strip()
    error = _validate_name(name, "Department name")
    if error:
        return {"error": error}
    db = SessionLocal()
    try:
        if _find_department_by_name(db, name):
            return {"error": f"Department '{name}' already exists."}
        dept = models.Department(department_name=name)
        db.add(dept)
        db.commit()
        db.refresh(dept)
        return {
            "message": f"Department '{dept.department_name}' added successfully.",
            "department": {"department_id": dept.department_id, "department_name": dept.department_name},
        }
    except Exception as e:
        db.rollback()
        return {"database_error": str(e)}
    finally:
        db.close()


def delete_department(department_id: int) -> dict:
    """Deletes a department by its department_id. Fails if the department still has students."""
    db = SessionLocal()
    try:
        dept = db.get(models.Department, department_id)
        if not dept:
            return {"error": f"Department with ID {department_id} not found."}
        student_count = db.query(models.Student).filter(models.Student.department_id == department_id).count()
        if student_count > 0:
            return {"error": f"Cannot delete '{dept.department_name}' because it has {student_count} student(s). Delete or move those students first."}
        name = dept.department_name
        db.delete(dept)
        db.commit()
        return {"message": f"Department '{name}' (ID {department_id}) deleted successfully."}
    except IntegrityError:
        db.rollback()
        return {"error": "This department is still linked to teachers, subjects, or classes. Remove those first."}
    except Exception as e:
        db.rollback()
        return {"database_error": str(e)}
    finally:
        db.close()


def add_student(student_name: str, department_name: str) -> dict:
    """Adds a new student to the department with the given name. The department must already exist."""
    name = student_name.strip()
    error = _validate_name(name, "Student name")
    if error:
        return {"error": error}
    db = SessionLocal()
    try:
        dept = _find_department_by_name(db, department_name)
        if not dept:
            return {"error": f"Department '{department_name.strip()}' not found. Add the department first or check the name."}
        student = models.Student(student_name=name, department_id=dept.department_id)
        db.add(student)
        db.commit()
        db.refresh(student)
        return {
            "message": f"Student '{student.student_name}' added to {dept.department_name} successfully.",
            "student": _student_dict(student),
        }
    except Exception as e:
        db.rollback()
        return {"database_error": str(e)}
    finally:
        db.close()


def delete_student(student_id: int) -> dict:
    """Deletes a student by their student_id. Fails if the student is still enrolled in classes or has attendance or fee records."""
    db = SessionLocal()
    try:
        student = db.get(models.Student, student_id)
        if not student:
            return {"error": f"Student with ID {student_id} not found."}
        name = student.student_name
        db.delete(student)
        db.commit()
        return {"message": f"Student '{name}' (ID {student_id}) deleted successfully."}
    except IntegrityError:
        db.rollback()
        return {"error": f"Student with ID {student_id} is still enrolled in classes or has attendance or fee records. Remove those first."}
    except Exception as e:
        db.rollback()
        return {"database_error": str(e)}
    finally:
        db.close()


def list_all_students() -> dict:
    """Lists every student with their department."""
    db = SessionLocal()
    try:
        rows = db.query(models.Student).order_by(models.Student.student_name).all()
        return {"count": len(rows), "students": [_student_dict(s) for s in rows]}
    except Exception as e:
        return {"database_error": str(e)}
    finally:
        db.close()


def update_department(department_id: int, new_department_name: str) -> dict:
    """Renames a department by its department_id. The new name must be unique (case-insensitive)."""
    name = new_department_name.strip()
    error = _validate_name(name, "Department name")
    if error:
        return {"error": error}
    db = SessionLocal()
    try:
        dept = db.get(models.Department, department_id)
        if not dept:
            return {"error": f"Department with ID {department_id} not found."}
        existing = _find_department_by_name(db, name)
        if existing and existing.department_id != department_id:
            return {"error": f"Department '{name}' already exists."}
        old_name = dept.department_name
        dept.department_name = name
        db.commit()
        return {"message": f"Department '{old_name}' renamed to '{name}' successfully."}
    except IntegrityError:
        db.rollback()
        return {"error": f"Department '{name}' already exists."}
    except Exception as e:
        db.rollback()
        return {"database_error": str(e)}
    finally:
        db.close()


def update_student(student_id: int, student_name: Optional[str] = None, department_name: Optional[str] = None) -> dict:
    """Updates a student by student_id. Pass student_name to rename, and/or department_name to move them to another existing department."""
    if student_name is None and department_name is None:
        return {"error": "Provide a new student_name, a new department_name, or both."}
    new_name = None
    if student_name is not None:
        new_name = student_name.strip()
        error = _validate_name(new_name, "Student name")
        if error:
            return {"error": error}
    db = SessionLocal()
    try:
        student = db.get(models.Student, student_id)
        if not student:
            return {"error": f"Student with ID {student_id} not found."}
        if department_name is not None:
            dept = _find_department_by_name(db, department_name)
            if not dept:
                return {"error": f"Department '{department_name.strip()}' not found."}
            student.department_id = dept.department_id
        if new_name is not None:
            student.student_name = new_name
        db.commit()
        db.refresh(student)
        return {
            "message": f"Student {student_id} updated successfully.",
            "student": _student_dict(student),
        }
    except Exception as e:
        db.rollback()
        return {"database_error": str(e)}
    finally:
        db.close()


def _validate_name(name: str, label: str) -> Optional[str]:
    if not name:
        return f"{label} cannot be empty."
    if len(name) > 100:
        return f"{label} must be 100 characters or fewer."
    return None


def _find_department_by_name(db, department_name: str):
    return (
        db.query(models.Department)
        .filter(func.lower(models.Department.department_name) == department_name.strip().lower())
        .first()
    )


def _class_query(class_name: Optional[str] = None) -> dict:
    db = SessionLocal()
    try:
        query = (
            db.query(models.ClassRoom, models.Department.department_name, models.Teacher.teacher_name)
            .join(models.Department, models.Department.department_id == models.ClassRoom.department_id)
            .outerjoin(models.Teacher, models.Teacher.teacher_id == models.ClassRoom.teacher_id)
        )
        if class_name is not None:
            query = query.filter(func.lower(models.ClassRoom.class_name).contains(class_name.strip().lower()))
        rows = query.order_by(models.ClassRoom.class_name).all()

        student_counts = dict(
            db.query(models.Enrollment.class_id, func.count(models.Enrollment.enrollment_id))
            .group_by(models.Enrollment.class_id)
            .all()
        )
        return {
            "count": len(rows),
            "classes": [
                {
                    "class_id": cls.class_id,
                    "class_name": cls.class_name,
                    "department_id": cls.department_id,
                    "department_name": dept_name,
                    "teacher_id": cls.teacher_id,
                    "teacher_name": teacher_name,
                    "student_count": student_counts.get(cls.class_id, 0),
                }
                for cls, dept_name, teacher_name in rows
            ],
        }
    except Exception as e:
        return {"database_error": str(e)}
    finally:
        db.close()


def _student_dict(student: models.Student) -> dict:
    return {
        "student_id": student.student_id,
        "student_name": student.student_name,
        "department_id": student.department_id,
        "department_name": student.department.department_name if student.department else None,
    }


# ========================================
# CHAT SESSIONS
# ========================================

# One Gemini chat per browser session so conversations don't leak between users.
sessions: Dict[str, object] = {}


def create_chat_session(model: str = MODEL_ID, history=None):
    return client.chats.create(
        model=model,
        history=history,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_INSTRUCTION,
            temperature=0.3,
            tools=[
                list_departments,
                search_students_by_name,
                list_students_in_department,
                list_classes,
                search_classes_by_name,
                list_students_in_class,
                add_department,
                delete_department,
                add_student,
                delete_student,
                list_all_students,
                update_department,
                update_student,
            ],
        ),
    )


class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None


class ChatResponse(BaseModel):
    reply: str
    session_id: str


class UploadResponse(BaseModel):
    document_id: str
    filename: str
    chunks: int
    characters: int
    message: str


def build_message_with_context(message: str) -> str:
    """Prepends the most relevant uploaded-document chunks to the user's question (simple RAG)."""
    try:
        matches = rag_service.retrieve(client, message)
    except Exception:
        traceback.print_exc()
        return message  # Answer without document context rather than failing the chat

    if not matches:
        return message
    excerpts = "\n\n".join(f"[From {m['filename']}]\n{m['text']}" for m in matches)
    return (
        "Excerpts from documents the user uploaded:\n\n"
        f"{excerpts}\n\n"
        f"User question: {message}"
    )


@router.post("/chat", response_model=ChatResponse)
def chat_endpoint(request: ChatRequest):
    if not request.message.strip():
        return JSONResponse(status_code=400, content={"detail": "Message cannot be empty."})

    session_id = request.session_id or uuid.uuid4().hex
    chat = sessions.get(session_id) or create_chat_session()
    sessions[session_id] = chat

    message = build_message_with_context(request.message)
    try:
        try:
            response = chat.send_message(message)
        except APIError as e:
            # Overloaded, timed out, or over quota on the primary model: move this conversation to the fallback model and retry once.
            if e.code not in FALLBACK_STATUS_CODES:
                raise
            traceback.print_exc()
            chat = create_chat_session(FALLBACK_MODEL_ID, history=chat.get_history(curated=True))
            sessions[session_id] = chat
            response = chat.send_message(message)
        return ChatResponse(reply=response.text or "No response generated.", session_id=session_id)
    except Exception as e:
        traceback.print_exc()
        sessions.pop(session_id, None)  # Drop the broken session so the next message starts fresh
        return JSONResponse(status_code=500, content={"detail": "The assistant is unavailable right now. Please try again."})


@router.post("/upload", response_model=UploadResponse)
def upload_endpoint(file: UploadFile = File(...)):
    filename = file.filename or "upload"
    if rag_service.file_extension(filename) not in rag_service.SUPPORTED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Unsupported file type. Upload a PDF, DOCX, TXT, MD, CSV, JSON, or an image (PNG, JPG, WEBP, GIF).",
        )

    data = file.file.read(MAX_UPLOAD_BYTES + 1)
    if not data:
        raise HTTPException(status_code=400, detail="The uploaded file is empty.")
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="File is too large. The limit is 10 MB.")

    try:
        result = rag_service.ingest_document(client, filename, data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail="Could not process this file. Please try again.")

    return UploadResponse(
        **result,
        message=f"Added '{filename}' to the knowledge base in {result['chunks']} chunk(s). You can now ask questions about it.",
    )

