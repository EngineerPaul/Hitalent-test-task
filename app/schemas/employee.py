from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, field_validator

from app.schemas.validation import validate_trimmed_nonempty_string


class EmployeeCreateSchema(BaseModel):
    full_name: str
    position: str
    hired_at: date | None = None

    @field_validator("full_name", mode="before")
    @classmethod
    def validate_full_name(cls, value: object) -> str:
        return validate_trimmed_nonempty_string(value, field_name="full_name")

    @field_validator("position", mode="before")
    @classmethod
    def validate_position(cls, value: object) -> str:
        return validate_trimmed_nonempty_string(value, field_name="position")


class EmployeeReadSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    department_id: int
    full_name: str
    position: str
    hired_at: date | None
    created_at: datetime
