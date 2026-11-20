from typing import List, Optional

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database import Base


class Department(Base):
    __tablename__ = "departments"

    department_id: Mapped[int] = mapped_column(primary_key=True, index=True)
    department_name: Mapped[str]

    students: Mapped[List["Student"]] = relationship(back_populates="department")


class Student(Base):
    __tablename__ = "students"

    student_id: Mapped[int] = mapped_column(primary_key=True, index=True)
    student_name: Mapped[str]
    department_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("departments.department_id")
    )

    department: Mapped[Optional[Department]] = relationship(back_populates="students")

    @property
    def department_name(self) -> Optional[str]:
        """Return the name of the student's department, or None if unassigned."""
        return self.department.department_name if self.department else None
