from decimal import Decimal

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.exceptions import EmployeeAlreadyExistsError
from app.models import Employee


class EmployeeRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get_all(self) -> list[Employee]:
        return list(self.session.scalars(select(Employee).order_by(Employee.eid)).all())

    def get_by_id(self, eid: int) -> Employee | None:
        return self.session.get(Employee, eid)

    def create(
        self,
        eid: int,
        name: str,
        age: int,
        salary: Decimal,
        designation: str,
    ) -> Employee:
        employee = Employee(eid=eid, name=name, age=age, salary=salary, designation=designation)
        self.session.add(employee)
        try:
            self.session.commit()
        except IntegrityError as error:
            self.session.rollback()
            raise EmployeeAlreadyExistsError(eid) from error
        self.session.refresh(employee)
        return employee

    def update(
        self,
        employee: Employee,
        name: str,
        age: int,
        salary: Decimal,
        designation: str,
    ) -> Employee:
        employee.name = name
        employee.age = age
        employee.salary = salary
        employee.designation = designation
        self.session.commit()
        self.session.refresh(employee)
        return employee

    def delete(self, employee: Employee) -> None:
        self.session.delete(employee)
        self.session.commit()

    def delete_all(self) -> int:
        result = self.session.execute(delete(Employee))
        self.session.commit()
        return result.rowcount or 0