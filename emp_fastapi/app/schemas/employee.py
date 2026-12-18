from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class EmployeeFields(BaseModel):
    name: str = Field(min_length=2, max_length=100, examples=["Asha Kumar"])
    age: int = Field(ge=18, le=100, examples=[32])
    salary: Decimal = Field(ge=0, max_digits=12, decimal_places=2, examples=[75000.00])
    designation: str = Field(min_length=2, max_length=100, examples=["Software Engineer"])

    @field_validator("name", "designation")
    @classmethod
    def normalize_required_text(cls, value: str) -> str:
        normalized = " ".join(value.split())
        if len(normalized) < 2:
            raise ValueError("must contain at least 2 non-whitespace characters")
        return normalized


class EmployeeCreate(EmployeeFields):
    eid: int = Field(ge=1, examples=[1001])

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "eid": 1001,
                    "name": "Asha Kumar",
                    "age": 32,
                    "salary": 75000,
                    "designation": "Software Engineer",
                }
            ]
        }
    )


class EmployeeUpdate(EmployeeFields):
    pass


class EmployeeRead(BaseModel):
    eid: int
    name: str
    age: int
    salary: float
    designation: str

    model_config = ConfigDict(from_attributes=True)


class DeleteAllResponse(BaseModel):
    deleted_count: int