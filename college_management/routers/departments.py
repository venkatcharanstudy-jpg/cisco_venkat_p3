from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

import models
import schemas
from database import get_db
from exceptions import (
    DepartmentNotFoundException,
    DepartmentNameAlreadyExistsException,
    InvalidDepartmentException,
    DatabaseException,
)

router = APIRouter(prefix="/departments", tags=["departments"])


@router.post("/", response_model=schemas.Department)
def create_department(
    department: schemas.DepartmentCreate, db: Session = Depends(get_db)
):
    try:
        # Check if department already exists
        existing = db.query(models.Department).filter(
            models.Department.department_name == department.department_name
        ).first()
        if existing:
            raise DepartmentNameAlreadyExistsException(
                f"Department '{department.department_name}' already exists"
            )

        db_dept = models.Department(department_name=department.department_name)
        db.add(db_dept)
        db.commit()
        db.refresh(db_dept)
        return db_dept
    except IntegrityError as e:
        db.rollback()
        raise DepartmentNameAlreadyExistsException(
            "Department with this name already exists"
        )
    except (DepartmentNameAlreadyExistsException, InvalidDepartmentException):
        raise
    except Exception as e:
        db.rollback()
        raise DatabaseException(f"Failed to create department: {str(e)}")


@router.get("/", response_model=List[schemas.Department])
def get_all_departments(db: Session = Depends(get_db)):
    try:
        return db.query(models.Department).all()
    except Exception as e:
        raise DatabaseException(f"Failed to retrieve departments: {str(e)}")


@router.get("/{department_id}", response_model=schemas.DepartmentWithStudents)
def get_department(department_id: int, db: Session = Depends(get_db)):
    try:
        if department_id <= 0:
            raise InvalidDepartmentException("Department ID must be a positive integer")

        db_dept = db.query(models.Department).filter(
            models.Department.department_id == department_id
        ).first()
        if not db_dept:
            raise DepartmentNotFoundException(
                f"Department with ID {department_id} not found"
            )
        return db_dept
    except (DepartmentNotFoundException, InvalidDepartmentException):
        raise
    except Exception as e:
        raise DatabaseException(f"Failed to retrieve department: {str(e)}")


@router.put("/{department_id}", response_model=schemas.Department)
def update_department(
    department_id: int,
    department: schemas.DepartmentCreate,
    db: Session = Depends(get_db),
):
    try:
        if department_id <= 0:
            raise InvalidDepartmentException("Department ID must be a positive integer")

        db_dept = db.query(models.Department).filter(
            models.Department.department_id == department_id
        ).first()
        if not db_dept:
            raise DepartmentNotFoundException(
                f"Department with ID {department_id} not found"
            )

        # Check if new name already exists (excluding current department)
        existing = db.query(models.Department).filter(
            models.Department.department_name == department.department_name,
            models.Department.department_id != department_id,
        ).first()
        if existing:
            raise DepartmentNameAlreadyExistsException(
                f"Department '{department.department_name}' already exists"
            )

        db_dept.department_name = department.department_name
        db.commit()
        db.refresh(db_dept)
        return db_dept
    except IntegrityError as e:
        db.rollback()
        raise DepartmentNameAlreadyExistsException(
            "Department with this name already exists"
        )
    except (
        DepartmentNotFoundException,
        DepartmentNameAlreadyExistsException,
        InvalidDepartmentException,
    ):
        raise
    except Exception as e:
        db.rollback()
        raise DatabaseException(f"Failed to update department: {str(e)}")


@router.delete("/{department_id}")
def delete_department(department_id: int, db: Session = Depends(get_db)):
    try:
        if department_id <= 0:
            raise InvalidDepartmentException("Department ID must be a positive integer")

        db_dept = db.query(models.Department).filter(
            models.Department.department_id == department_id
        ).first()
        if not db_dept:
            raise DepartmentNotFoundException(
                f"Department with ID {department_id} not found"
            )

        # Check if department has students
        student_count = db.query(models.Student).filter(
            models.Student.department_id == department_id
        ).count()
        if student_count > 0:
            raise InvalidDepartmentException(
                f"Cannot delete department with {student_count} students. Remove students first."
            )

        db.delete(db_dept)
        db.commit()
        return {"message": f"Department with ID {department_id} deleted successfully"}
    except (
        DepartmentNotFoundException,
        InvalidDepartmentException,
    ):
        raise
    except Exception as e:
        db.rollback()
        raise DatabaseException(f"Failed to delete department: {str(e)}")
