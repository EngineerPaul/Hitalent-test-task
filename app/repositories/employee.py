from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.employee import EmployeeModel


class EmployeeRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(
        self,
        department_id: int,
        full_name: str,
        position: str,
        hired_at=None,
    ) -> EmployeeModel:
        employee = EmployeeModel(
            department_id=department_id,
            full_name=full_name,
            position=position,
            hired_at=hired_at,
        )
        self._session.add(employee)
        await self._session.flush()
        await self._session.refresh(employee)
        return employee

    async def get_by_department_ids(
        self, department_ids: list[int]
    ) -> list[EmployeeModel]:
        if not department_ids:
            return []
        result = await self._session.execute(
            select(EmployeeModel)
            .where(EmployeeModel.department_id.in_(department_ids))
            .order_by(EmployeeModel.created_at.asc())
        )
        return list(result.scalars().all())

    async def count_by_department(self, department_id: int) -> int:
        result = await self._session.execute(
            select(EmployeeModel.id).where(
                EmployeeModel.department_id == department_id
            )
        )
        return len(result.fetchall())
