from datetime import date
from typing import List, Literal, Optional

from pydantic import BaseModel, Field, field_validator


class DepartmentBase(BaseModel):
    department_name: str = Field(
        ..., min_length=1, max_length=100, description="Department name"
    )

    @field_validator("department_name")
    @classmethod
    def validate_department_name(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Department name cannot be empty or whitespace")
        if len(v.strip()) > 100:
            raise ValueError("Department name cannot exceed 100 characters")
        return v.strip()


class DepartmentCreate(DepartmentBase):
    pass


class Department(DepartmentBase):
    department_id: int

    class Config:
        from_attributes = True


class StudentBase(BaseModel):
    student_name: str = Field(
        ..., min_length=1, max_length=100, description="Student name"
    )
    department_id: int = Field(..., gt=0, description="Department ID must be positive")

    @field_validator("student_name")
    @classmethod
    def validate_student_name(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Student name cannot be empty or whitespace")
        if len(v.strip()) > 100:
            raise ValueError("Student name cannot exceed 100 characters")
        return v.strip()

    @field_validator("department_id")
    @classmethod
    def validate_department_id(cls, v: int) -> int:
        if v <= 0:
            raise ValueError("Department ID must be a positive integer")
        return v


class StudentCreate(StudentBase):
    pass


class Student(StudentBase):
    student_id: int

    class Config:
        from_attributes = True


class DepartmentWithStudents(Department):
    students: List[Student] = []

    class Config:
        from_attributes = True


class ErrorResponse(BaseModel):
    """Standard error response format."""
    detail: str
    error_code: str
    status_code: int


class SuccessResponse(BaseModel):
    """Standard success response format."""
    message: str
    data: Optional[dict] = None


# Authentication Schemas
class UserRegister(BaseModel):
    username: str = Field(..., min_length=3, max_length=100, description="Username")
    email: str = Field(..., description="Email address")
    password: str = Field(..., min_length=6, description="Password (min 6 characters)")

    @field_validator("username")
    @classmethod
    def validate_username(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Username cannot be empty")
        if len(v.strip()) < 3:
            raise ValueError("Username must be at least 3 characters")
        return v.strip()

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: str) -> str:
        if "@" not in v or "." not in v:
            raise ValueError("Invalid email format")
        return v.lower().strip()

    @field_validator("password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        if len(v) < 6:
            raise ValueError("Password must be at least 6 characters")
        return v


class UserLogin(BaseModel):
    username: str = Field(..., description="Username")
    password: str = Field(..., description="Password")


class UserResponse(BaseModel):
    user_id: int
    username: str
    email: str

    class Config:
        from_attributes = True


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


# Management Schemas (teachers, subjects, classes, attendance, fees)
def _clean_required_name(v: str, label: str) -> str:
    v = v.strip()
    if not v:
        raise ValueError(f"{label} cannot be empty or whitespace")
    if len(v) > 100:
        raise ValueError(f"{label} cannot exceed 100 characters")
    return v


def _positive_id(v: Optional[int], label: str) -> Optional[int]:
    if v is not None and v <= 0:
        raise ValueError(f"{label} must be a positive integer")
    return v


class TeacherBase(BaseModel):
    teacher_name: str = Field(..., min_length=1, max_length=100)
    email: Optional[str] = Field(None, max_length=255)
    department_id: int = Field(..., gt=0)

    @field_validator("teacher_name")
    @classmethod
    def validate_teacher_name(cls, v: str) -> str:
        return _clean_required_name(v, "Teacher name")

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: Optional[str]) -> Optional[str]:
        if v is None or not v.strip():
            return None
        v = v.strip().lower()
        if "@" not in v or "." not in v:
            raise ValueError("Invalid email format")
        return v


class TeacherCreate(TeacherBase):
    pass


class Teacher(TeacherBase):
    teacher_id: int
    department_name: Optional[str] = None

    class Config:
        from_attributes = True


class SubjectBase(BaseModel):
    subject_name: str = Field(..., min_length=1, max_length=100)
    department_id: int = Field(..., gt=0)
    teacher_id: Optional[int] = None

    @field_validator("subject_name")
    @classmethod
    def validate_subject_name(cls, v: str) -> str:
        return _clean_required_name(v, "Subject name")

    @field_validator("teacher_id")
    @classmethod
    def validate_teacher_id(cls, v: Optional[int]) -> Optional[int]:
        return _positive_id(v, "Teacher ID")


class SubjectCreate(SubjectBase):
    pass


class Subject(SubjectBase):
    subject_id: int
    department_name: Optional[str] = None
    teacher_name: Optional[str] = None

    class Config:
        from_attributes = True


class ClassBase(BaseModel):
    class_name: str = Field(..., min_length=1, max_length=100)
    department_id: int = Field(..., gt=0)
    teacher_id: Optional[int] = None

    @field_validator("class_name")
    @classmethod
    def validate_class_name(cls, v: str) -> str:
        return _clean_required_name(v, "Class name")

    @field_validator("teacher_id")
    @classmethod
    def validate_teacher_id(cls, v: Optional[int]) -> Optional[int]:
        return _positive_id(v, "Teacher ID")


class ClassCreate(ClassBase):
    pass


class ClassOut(ClassBase):
    class_id: int
    department_name: Optional[str] = None
    teacher_name: Optional[str] = None
    student_count: int = 0

    class Config:
        from_attributes = True


class EnrollmentCreate(BaseModel):
    student_id: int = Field(..., gt=0)


class AttendanceMark(BaseModel):
    student_id: int = Field(..., gt=0)
    status: Literal["present", "absent", "late"]


class AttendanceBulk(BaseModel):
    class_id: int = Field(..., gt=0)
    attendance_date: date
    records: List[AttendanceMark] = Field(..., min_length=1)


class AttendanceOut(BaseModel):
    attendance_id: int
    class_id: int
    student_id: int
    attendance_date: date
    status: str

    class Config:
        from_attributes = True


class FeeBase(BaseModel):
    student_id: int = Field(..., gt=0)
    title: str = Field(..., min_length=1, max_length=100)
    amount: float = Field(..., gt=0)
    paid_amount: float = Field(0, ge=0)
    due_date: date

    @field_validator("title")
    @classmethod
    def validate_title(cls, v: str) -> str:
        return _clean_required_name(v, "Fee title")

    @field_validator("paid_amount")
    @classmethod
    def validate_paid_amount(cls, v: float, info) -> float:
        amount = info.data.get("amount")
        if amount is not None and v > amount:
            raise ValueError("Paid amount cannot exceed the fee amount")
        return v


class FeeCreate(FeeBase):
    pass


class FeeOut(FeeBase):
    fee_id: int
    student_name: Optional[str] = None
    status: str

    class Config:
        from_attributes = True
