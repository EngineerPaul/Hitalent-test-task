from collections import defaultdict

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.department import DepartmentModel
from app.models.employee import EmployeeModel


class DepartmentRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, department_id: int) -> DepartmentModel | None:
        result = await self._session.execute(
            select(DepartmentModel).where(DepartmentModel.id == department_id)
        )
        return result.scalar_one_or_none()

    async def create(self, name: str, parent_id: int | None) -> DepartmentModel:
        dept = DepartmentModel(name=name, parent_id=parent_id)
        self._session.add(dept)
        await self._session.flush()
        await self._session.refresh(dept)
        return dept

    async def update(
        self,
        department: DepartmentModel,
        *,
        name: str | None = None,
        parent_id: int | None = None,
        set_parent: bool = False,
    ) -> DepartmentModel:
        if name is not None:
            department.name = name
        if set_parent:
            department.parent_id = parent_id
        await self._session.flush()
        await self._session.refresh(department)
        return department

    async def delete(self, department_id: int) -> bool:
        dept = await self.get_by_id(department_id)
        if dept is None:
            return False
        await self._session.delete(dept)
        await self._session.flush()
        return True

    async def sibling_name_exists(
        self,
        name: str,
        parent_id: int | None,
        exclude_id: int | None = None,
    ) -> bool:
        stmt = select(DepartmentModel.id).where(
            DepartmentModel.name == name,
            DepartmentModel.parent_id == parent_id
            if parent_id is not None
            else DepartmentModel.parent_id.is_(None),
        )
        if exclude_id is not None:
            stmt = stmt.where(DepartmentModel.id != exclude_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none() is not None

    async def _children_by_parent_id(self) -> dict[int | None, list[int]]:
        result = await self._session.execute(
            select(DepartmentModel.id, DepartmentModel.parent_id)
        )
        children: dict[int | None, list[int]] = defaultdict(list)
        for dept_id, parent_id in result.all():
            children[parent_id].append(dept_id)
        return children

    async def get_subtree_ids(self, root_id: int) -> list[int]:
        children = await self._children_by_parent_id()
        ids = [root_id]
        frontier = [root_id]
        while frontier:
            next_frontier: list[int] = []
            for parent_id in frontier:
                for child_id in children.get(parent_id, []):
                    ids.append(child_id)
                    next_frontier.append(child_id)
            frontier = next_frontier
        return ids

    async def get_descendants_within_depth(
        self, root_id: int, depth: int
    ) -> list[DepartmentModel]:
        result = await self._session.execute(
            select(DepartmentModel).order_by(DepartmentModel.id)
        )
        by_id = {dept.id: dept for dept in result.scalars().all()}
        root = by_id.get(root_id)
        if root is None:
            return []

        children: dict[int | None, list[int]] = defaultdict(list)
        for dept in by_id.values():
            children[dept.parent_id].append(dept.id)

        collected = [root]
        frontier = [root_id]
        for _ in range(depth - 1):
            next_frontier: list[int] = []
            for parent_id in frontier:
                for child_id in children.get(parent_id, []):
                    collected.append(by_id[child_id])
                    next_frontier.append(child_id)
            if not next_frontier:
                break
            frontier = next_frontier
        return collected

    async def reassign_employees(
        self, department_ids: list[int], target_id: int
    ) -> None:
        if not department_ids:
            return
        await self._session.execute(
            update(EmployeeModel)
            .where(EmployeeModel.department_id.in_(department_ids))
            .values(department_id=target_id)
        )
        await self._session.flush()

    async def is_integrity_duplicate(self, exc: IntegrityError) -> bool:
        return "uq_departments_parent_id_name" in str(exc.orig)
