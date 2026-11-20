from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

import models
import schemas
from database import get_db
from exceptions import (
    StudentNotFoundException,
    DepartmentNotFoundException,
    InvalidStudentException,
    DatabaseException,
)

router = APIRouter(prefix="/students", tags=["students"])


@router.post("/", response_model=schemas.Student)
def create_student(student: schemas.StudentCreate, db: Session = Depends(get_db)):
    try:
        # Validate department exists
        db_dept = db.query(models.Department).filter(
            models.Department.department_id == student.department_id
        ).first()
        if not db_dept:
            raise DepartmentNotFoundException(
                f"Department with ID {student.department_id} not found"
            )

        db_student = models.Student(
            student_name=student.student_name, department_id=student.department_id
        )
        db.add(db_student)
        db.commit()
        db.refresh(db_student)
        return db_student
    except (DepartmentNotFoundException, InvalidStudentException):
        raise
    except Exception as e:
        db.rollback()
        raise DatabaseException(f"Failed to create student: {str(e)}")


@router.get("/", response_model=List[schemas.Student])
def get_all_students(db: Session = Depends(get_db)):
    try:
        return db.query(models.Student).all()
    except Exception as e:
        raise DatabaseException(f"Failed to retrieve students: {str(e)}")


@router.get("/{student_id}", response_model=schemas.Student)
def get_student(student_id: int, db: Session = Depends(get_db)):
    try:
        if student_id <= 0:
            raise InvalidStudentException("Student ID must be a positive integer")

        db_student = db.query(models.Student).filter(
            models.Student.student_id == student_id
        ).first()
        if not db_student:
            raise StudentNotFoundException(
                f"Student with ID {student_id} not found"
            )
        return db_student
    except (InvalidStudentException, StudentNotFoundException):
        raise
    except Exception as e:
        raise DatabaseException(f"Failed to retrieve student: {str(e)}")


@router.put("/{student_id}", response_model=schemas.Student)
def update_student(
    student_id: int, student: schemas.StudentCreate, db: Session = Depends(get_db)
):
    try:
        if student_id <= 0:
            raise InvalidStudentException("Student ID must be a positive integer")

        db_student = db.query(models.Student).filter(
            models.Student.student_id == student_id
        ).first()
        if not db_student:
            raise StudentNotFoundException(
                f"Student with ID {student_id} not found"
            )

        # Validate department exists
        db_dept = db.query(models.Department).filter(
            models.Department.department_id == student.department_id
        ).first()
        if not db_dept:
            raise DepartmentNotFoundException(
                f"Department with ID {student.department_id} not found"
            )

        db_student.student_name = student.student_name
        db_student.department_id = student.department_id
        db.commit()
        db.refresh(db_student)
        return db_student
    except (
        StudentNotFoundException,
        DepartmentNotFoundException,
        InvalidStudentException,
    ):
        raise
    except Exception as e:
        db.rollback()
        raise DatabaseException(f"Failed to update student: {str(e)}")


@router.delete("/{student_id}")
def delete_student(student_id: int, db: Session = Depends(get_db)):
    try:
        if student_id <= 0:
            raise InvalidStudentException("Student ID must be a positive integer")

        db_student = db.query(models.Student).filter(
            models.Student.student_id == student_id
        ).first()
        if not db_student:
            raise StudentNotFoundException(
                f"Student with ID {student_id} not found"
            )
        db.delete(db_student)
        db.commit()
        return {"message": f"Student with ID {student_id} deleted successfully"}
    except (StudentNotFoundException, InvalidStudentException):
        raise
    except Exception as e:
        db.rollback()
        raise DatabaseException(f"Failed to delete student: {str(e)}")


@router.get("/department/{department_id}", response_model=List[schemas.Student])
def get_students_by_department(department_id: int, db: Session = Depends(get_db)):
    try:
        if department_id <= 0:
            raise InvalidStudentException("Department ID must be a positive integer")

        # Check if department exists
        db_dept = db.query(models.Department).filter(
            models.Department.department_id == department_id
        ).first()
        if not db_dept:
            raise DepartmentNotFoundException(
                f"Department with ID {department_id} not found"
            )

        return db.query(models.Student).filter(
            models.Student.department_id == department_id
        ).all()
    except (DepartmentNotFoundException, InvalidStudentException):
        raise
    except Exception as e:
        raise DatabaseException(f"Failed to retrieve students: {str(e)}")
