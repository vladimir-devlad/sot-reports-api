# app/models/user_hierarchy.py
from datetime import datetime

from sqlalchemy import Boolean, ForeignKey, Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.database import Base


class UserHierarchy(Base):
    __tablename__ = "user_hierarchy"

    __table_args__ = (
        UniqueConstraint("parent_user_id", "child_user_id", name="uq_hierarchy"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    parent_user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=False
    )
    child_user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=False
    )
    assigned_by: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=False
    )
    assigned_at: Mapped[datetime] = mapped_column(
        nullable=False, server_default=func.now()
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    # =============================================
    # RELACIONES
    # =============================================
    parent = relationship(
        "User", foreign_keys=[parent_user_id], lazy="selectin", overlaps="subordinates"
    )
    child = relationship(
        "User", foreign_keys=[child_user_id], lazy="selectin", overlaps="superiors"
    )
    assigned_by_user = relationship("User", foreign_keys=[assigned_by], lazy="selectin")

    def __repr__(self) -> str:
        return f"<UserHierarchy id={self.id} parent={self.parent_user_id} child={self.child_user_id}>"
