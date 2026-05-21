from fastapi import HTTPException

from app.repositories.department import DepartmentRepository
from app.repositories.employee import EmployeeRepository
from app.schemas.employee import EmployeeCreateSchema, EmployeeReadSchema


class EmployeeService:
    def __init__(
        self,
        dept_repo: DepartmentRepository,
        emp_repo: EmployeeRepository,
    ) -> None:
        self._dept_repo = dept_repo
        self._emp_repo = emp_repo

    async def create(
        self, department_id: int, data: EmployeeCreateSchema
    ) -> EmployeeReadSchema:
        dept = await self._dept_repo.get_by_id(department_id)
        if dept is None:
            raise HTTPException(404, "Department not found")

        employee = await self._emp_repo.create(
            department_id=department_id,
            full_name=data.full_name,
            position=data.position,
            hired_at=data.hired_at,
        )
        return EmployeeReadSchema.model_validate(employee)
