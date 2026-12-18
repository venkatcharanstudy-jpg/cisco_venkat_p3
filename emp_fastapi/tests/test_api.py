from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.main import create_app
from app.models import Employee  # noqa: F401


@pytest.fixture
def client() -> Iterator[TestClient]:
    engine = create_engine(
        "sqlite+pysqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    app = create_app(database_url="sqlite+pysqlite://", engine=engine)
    with TestClient(app) as test_client:
        yield test_client


def employee_payload(**overrides: object) -> dict[str, object]:
    return {
        "eid": 1001,
        "name": "Asha Kumar",
        "age": 32,
        "salary": 75000.00,
        "designation": "Software Engineer",
        **overrides,
    }


def test_employee_crud_and_delete_all(client: TestClient) -> None:
    created = client.post("/employees", json=employee_payload())
    assert created.status_code == 201
    employee = created.json()
    eid = employee["eid"]
    assert eid == 1001
    assert employee["salary"] == 75000.0

    assert client.get("/employees").json() == [employee]
    assert client.get(f"/employees/{eid}").json() == employee

    updated = client.put(
        f"/employees/{eid}",
        json=employee_payload(name="Asha Rao", salary=82000.00),
    )
    assert updated.status_code == 200
    assert updated.json()["name"] == "Asha Rao"
    assert updated.json()["salary"] == 82000.0

    second = client.post("/employees", json=employee_payload(eid=1002, name="Ravi Shah"))
    assert second.status_code == 201
    assert client.delete("/employees").json() == {"deleted_count": 2}
    assert client.get("/employees").json() == []


def test_delete_by_id_and_not_found_exception(client: TestClient) -> None:
    created = client.post("/employees", json=employee_payload(eid=2001))
    eid = created.json()["eid"]
    assert client.delete(f"/employees/{eid}").status_code == 204

    missing = client.get(f"/employees/{eid}")
    assert missing.status_code == 404
    assert missing.json() == {"detail": f"Employee with eid {eid} was not found."}
    assert client.delete(f"/employees/{eid}").status_code == 404


def test_duplicate_employee_id_returns_conflict(client: TestClient) -> None:
    assert client.post("/employees", json=employee_payload(eid=3001)).status_code == 201
    duplicate = client.post("/employees", json=employee_payload(eid=3001, name="Another Person"))
    assert duplicate.status_code == 409
    assert duplicate.json() == {"detail": "Employee with eid 3001 already exists."}


@pytest.mark.parametrize(
    "overrides",
    [
        {"name": " "},
        {"age": 17},
        {"age": 101},
        {"salary": -1},
        {"designation": " "},
        {"eid": 0},
    ],
)
def test_create_validation_returns_422(client: TestClient, overrides: dict[str, object]) -> None:
    response = client.post("/employees", json=employee_payload(**overrides))
    assert response.status_code == 422


def test_invalid_employee_id_is_rejected(client: TestClient) -> None:
    assert client.get("/employees/0").status_code == 422