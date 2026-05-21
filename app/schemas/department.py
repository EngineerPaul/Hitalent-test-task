from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.employee import EmployeeReadSchema
from app.schemas.validation import validate_trimmed_nonempty_string


class DepartmentCreateSchema(BaseModel):
    name: str
    parent_id: int | None = None

    @field_validator("name", mode="before")
    @classmethod
    def validate_name(cls, value: object) -> str:
        return validate_trimmed_nonempty_string(value, field_name="name")


class DepartmentUpdateSchema(BaseModel):
    name: str | None = None
    parent_id: int | None = None

    @field_validator("name", mode="before")
    @classmethod
    def validate_name(cls, value: object) -> str | None:
        if value is None:
            return None
        return validate_trimmed_nonempty_string(value, field_name="name")


class DepartmentReadSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    parent_id: int | None
    created_at: datetime


class DepartmentTreeNodeSchema(BaseModel):
    department: DepartmentReadSchema
    employees: list[EmployeeReadSchema] = Field(default_factory=list)
    children: list["DepartmentTreeNodeSchema"] = Field(default_factory=list)


DepartmentTreeNodeSchema.model_rebuild()
