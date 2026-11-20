from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from database import get_db
from models import Department, Student
from schemas import StudentCreate, StudentOut

router = APIRouter(prefix="/api/students", tags=["students"])


@router.get("/", response_model=list[StudentOut])
def list_students(db: Session = Depends(get_db)):
    """Return all students with their department names."""
    return db.scalars(select(Student)).all()


@router.post("/", response_model=StudentOut, status_code=status.HTTP_201_CREATED)
def create_student(payload: StudentCreate, db: Session = Depends(get_db)):
    """Create a student in an existing department.

    Raises:
        HTTPException: 404 if the department does not exist.
    """
    if db.get(Department, payload.department_id) is None:
        raise HTTPException(status_code=404, detail="Department not found")

    student = Student(student_name=payload.student_name, department_id=payload.department_id)
    db.add(student)
    db.commit()
    db.refresh(student)
    return student
