from app.exceptions import EmployeeAlreadyExistsError, EmployeeNotFoundError
from app.models import Employee
from app.repositories.employee_repository import EmployeeRepository
from app.schemas.employee import EmployeeCreate, EmployeeUpdate


class EmployeeService:
    def __init__(self, repository: EmployeeRepository) -> None:
        self.repository = repository

    def get_all(self) -> list[Employee]:
        return self.repository.get_all()

    def get_by_id(self, eid: int) -> Employee:
        employee = self.repository.get_by_id(eid)
        if employee is None:
            raise EmployeeNotFoundError(eid)
        return employee

    def create(self, payload: EmployeeCreate) -> Employee:
        if self.repository.get_by_id(payload.eid) is not None:
            raise EmployeeAlreadyExistsError(payload.eid)
        return self.repository.create(**payload.model_dump())

    def update(self, eid: int, payload: EmployeeUpdate) -> Employee:
        employee = self.get_by_id(eid)
        return self.repository.update(employee, **payload.model_dump())

    def delete(self, eid: int) -> None:
        employee = self.get_by_id(eid)
        self.repository.delete(employee)

    def delete_all(self) -> int:
        return self.repository.delete_all()