from typing import Annotated

from fastapi import APIRouter, Depends, Path, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.db.session import get_session
from app.repositories.employee_repository import EmployeeRepository
from app.schemas.employee import DeleteAllResponse, EmployeeCreate, EmployeeRead, EmployeeUpdate
from app.services.employee_service import EmployeeService

router = APIRouter(prefix="/employees", tags=["Employees"])
SessionDep = Annotated[Session, Depends(get_session)]
Eid = Annotated[int, Path(ge=1, description="Employee ID")]


def get_employee_service(session: SessionDep) -> EmployeeService:
    return EmployeeService(EmployeeRepository(session))


ServiceDep = Annotated[EmployeeService, Depends(get_employee_service)]


@router.post("", response_model=EmployeeRead, status_code=status.HTTP_201_CREATED)
def add_employee(payload: EmployeeCreate, service: ServiceDep) -> EmployeeRead:
    return service.create(payload)


@router.get("", response_model=list[EmployeeRead])
def get_all_employees(service: ServiceDep) -> list[EmployeeRead]:
    return service.get_all()


@router.get("/{eid}", response_model=EmployeeRead)
def get_employee_by_id(eid: Eid, service: ServiceDep) -> EmployeeRead:
    return service.get_by_id(eid)


@router.put("/{eid}", response_model=EmployeeRead)
def update_employee(eid: Eid, payload: EmployeeUpdate, service: ServiceDep) -> EmployeeRead:
    return service.update(eid, payload)


@router.delete("", response_model=DeleteAllResponse)
def delete_all_employees(service: ServiceDep) -> DeleteAllResponse:
    return DeleteAllResponse(deleted_count=service.delete_all())


@router.delete("/{eid}", status_code=status.HTTP_204_NO_CONTENT, response_class=Response)
def delete_employee_by_id(eid: Eid, service: ServiceDep) -> Response:
    service.delete(eid)
    return Response(status_code=status.HTTP_204_NO_CONTENT)