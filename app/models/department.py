from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Index, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.employee import EmployeeModel


class DepartmentModel(Base):
    """ORM model for the departments table."""

    __tablename__ = "departments"
    __table_args__ = (
        Index(
            "uq_departments_parent_id_name",
            "parent_id",
            "name",
            unique=True,
            postgresql_nulls_not_distinct=True,
        ),
        Index("ix_departments_parent_id", "parent_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    parent_id: Mapped[int | None] = mapped_column(
        ForeignKey("departments.id", ondelete="CASCADE"),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    parent: Mapped["DepartmentModel | None"] = relationship(
        "DepartmentModel",
        remote_side="DepartmentModel.id",
        back_populates="children",
    )
    children: Mapped[list["DepartmentModel"]] = relationship(
        "DepartmentModel",
        back_populates="parent",
        passive_deletes=True,
    )
    employees: Mapped[list["EmployeeModel"]] = relationship(
        "EmployeeModel",
        back_populates="department",
        cascade="all, delete-orphan",
    )
