from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError

from app.repositories.department import DepartmentRepository
from app.repositories.employee import EmployeeRepository
from app.schemas.department import (
    DepartmentCreateSchema,
    DepartmentReadSchema,
    DepartmentTreeNodeSchema,
    DepartmentUpdateSchema,
)
from app.schemas.employee import EmployeeReadSchema


class DepartmentService:
    def __init__(
        self,
        dept_repo: DepartmentRepository,
        emp_repo: EmployeeRepository,
    ) -> None:
        self._dept_repo = dept_repo
        self._emp_repo = emp_repo

    async def create(self, data: DepartmentCreateSchema) -> DepartmentReadSchema:
        if data.parent_id is not None:
            parent = await self._dept_repo.get_by_id(data.parent_id)
            if parent is None:
                raise HTTPException(404, "Parent department not found")

        if await self._dept_repo.sibling_name_exists(data.name, data.parent_id):
            raise HTTPException(409, "Department name must be unique among siblings")

        try:
            dept = await self._dept_repo.create(data.name, data.parent_id)
        except IntegrityError as exc:
            if await self._dept_repo.is_integrity_duplicate(exc):
                raise HTTPException(
                    409, "Department name must be unique among siblings"
                ) from exc
            raise

        return DepartmentReadSchema.model_validate(dept)

    async def get_tree(
        self,
        department_id: int,
        depth: int,
        include_employees: bool,
    ) -> DepartmentTreeNodeSchema:
        root = await self._dept_repo.get_by_id(department_id)
        if root is None:
            raise HTTPException(404, "Department not found")

        nodes = await self._dept_repo.get_descendants_within_depth(
            department_id, depth
        )
        dept_by_id = {d.id: d for d in nodes}

        employees_by_dept: dict[int, list[EmployeeReadSchema]] = {}
        if include_employees:
            emp_models = await self._emp_repo.get_by_department_ids(
                list(dept_by_id.keys())
            )
            for emp in emp_models:
                employees_by_dept.setdefault(emp.department_id, []).append(
                    EmployeeReadSchema.model_validate(emp)
                )

        children_map: dict[int | None, list[int]] = {}
        for dept in dept_by_id.values():
            children_map.setdefault(dept.parent_id, []).append(dept.id)

        def build_node(dept_id: int) -> DepartmentTreeNodeSchema:
            dept = dept_by_id[dept_id]
            child_ids = children_map.get(dept_id, [])
            return DepartmentTreeNodeSchema(
                department=DepartmentReadSchema.model_validate(dept),
                employees=employees_by_dept.get(dept_id, [])
                if include_employees
                else [],
                children=[build_node(child_id) for child_id in child_ids],
            )

        return build_node(department_id)

    async def update(
        self, department_id: int, data: DepartmentUpdateSchema
    ) -> DepartmentReadSchema:
        dept = await self._dept_repo.get_by_id(department_id)
        if dept is None:
            raise HTTPException(404, "Department not found")

        new_name = data.name
        parent_explicitly_set = "parent_id" in data.model_fields_set
        new_parent_id = data.parent_id if parent_explicitly_set else None

        if parent_explicitly_set:
            if new_parent_id == department_id:
                raise HTTPException(409, "Department cannot be its own parent")
            if new_parent_id is not None:
                parent = await self._dept_repo.get_by_id(new_parent_id)
                if parent is None:
                    raise HTTPException(404, "Parent department not found")
                if await self._would_create_cycle(department_id, new_parent_id):
                    raise HTTPException(409, "Moving department would create a cycle")

        effective_parent = (
            new_parent_id if parent_explicitly_set else dept.parent_id
        )
        effective_name = new_name if new_name is not None else dept.name

        if (new_name is not None or parent_explicitly_set) and (
            await self._dept_repo.sibling_name_exists(
                effective_name,
                effective_parent,
                exclude_id=department_id,
            )
        ):
            raise HTTPException(409, "Department name must be unique among siblings")

        try:
            updated = await self._dept_repo.update(
                dept,
                name=new_name,
                parent_id=new_parent_id,
                set_parent=parent_explicitly_set,
            )
        except IntegrityError as exc:
            if await self._dept_repo.is_integrity_duplicate(exc):
                raise HTTPException(
                    409, "Department name must be unique among siblings"
                ) from exc
            raise

        return DepartmentReadSchema.model_validate(updated)

    async def delete(
        self,
        department_id: int,
        mode: str,
        reassign_to_department_id: int | None,
    ) -> None:
        dept = await self._dept_repo.get_by_id(department_id)
        if dept is None:
            raise HTTPException(404, "Department not found")

        if mode == "cascade":
            await self._dept_repo.delete(department_id)
            return

        if mode == "reassign":
            if reassign_to_department_id is None:
                raise HTTPException(
                    400,
                    "reassign_to_department_id is required when mode=reassign",
                )
            subtree_ids = await self._dept_repo.get_subtree_ids(department_id)
            if reassign_to_department_id in subtree_ids:
                raise HTTPException(
                    409,
                    "reassign_to_department_id cannot be inside the subtree",
                )
            target = await self._dept_repo.get_by_id(reassign_to_department_id)
            if target is None:
                raise HTTPException(
                    404, "Target department for reassignment not found"
                )

            await self._dept_repo.reassign_employees(
                subtree_ids, reassign_to_department_id
            )
            await self._dept_repo.delete(department_id)
            return

        raise HTTPException(400, "mode must be 'cascade' or 'reassign'")

    async def _would_create_cycle(
        self, department_id: int, new_parent_id: int
    ) -> bool:
        current_id: int | None = new_parent_id
        while current_id is not None:
            if current_id == department_id:
                return True
            ancestor = await self._dept_repo.get_by_id(current_id)
            if ancestor is None:
                break
            current_id = ancestor.parent_id
        return False
