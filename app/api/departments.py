from typing import Literal

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.repositories.department import DepartmentRepository
from app.repositories.employee import EmployeeRepository
from app.schemas.department import (
    DepartmentCreateSchema,
    DepartmentReadSchema,
    DepartmentTreeNodeSchema,
    DepartmentUpdateSchema,
)
from app.schemas.employee import EmployeeCreateSchema, EmployeeReadSchema
from app.services.department import DepartmentService
from app.services.employee import EmployeeService

router = APIRouter()


def _department_service(session: AsyncSession) -> DepartmentService:
    dept_repo = DepartmentRepository(session)
    emp_repo = EmployeeRepository(session)
    return DepartmentService(dept_repo, emp_repo)


def _employee_service(session: AsyncSession) -> EmployeeService:
    dept_repo = DepartmentRepository(session)
    emp_repo = EmployeeRepository(session)
    return EmployeeService(dept_repo, emp_repo)


@router.post(
    "/",
    response_model=DepartmentReadSchema,
    status_code=status.HTTP_201_CREATED,
)
async def create_department(
    body: DepartmentCreateSchema,
    session: AsyncSession = Depends(get_db),
) -> DepartmentReadSchema:
    return await _department_service(session).create(body)


@router.post(
    "/{department_id}/employees/",
    response_model=EmployeeReadSchema,
    status_code=status.HTTP_201_CREATED,
)
async def create_employee(
    department_id: int,
    body: EmployeeCreateSchema,
    session: AsyncSession = Depends(get_db),
) -> EmployeeReadSchema:
    return await _employee_service(session).create(department_id, body)


@router.get("/{department_id}", response_model=DepartmentTreeNodeSchema)
async def get_department(
    department_id: int,
    depth: int = Query(default=1, ge=1, le=5),
    include_employees: bool = Query(default=True),
    session: AsyncSession = Depends(get_db),
) -> DepartmentTreeNodeSchema:
    return await _department_service(session).get_tree(
        department_id, depth, include_employees
    )


@router.patch("/{department_id}", response_model=DepartmentReadSchema)
async def update_department(
    department_id: int,
    body: DepartmentUpdateSchema,
    session: AsyncSession = Depends(get_db),
) -> DepartmentReadSchema:
    return await _department_service(session).update(department_id, body)


@router.delete("/{department_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_department(
    department_id: int,
    mode: Literal["cascade", "reassign"] = Query(...),
    reassign_to_department_id: int | None = Query(default=None),
    session: AsyncSession = Depends(get_db),
) -> Response:
    await _department_service(session).delete(
        department_id, mode, reassign_to_department_id
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
