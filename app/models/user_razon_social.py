# app/models/user_razon_social.py
from datetime import datetime

from sqlalchemy import Boolean, ForeignKey, Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.database import Base


class UserRazonSocial(Base):
    __tablename__ = "user_razon_social"

    __table_args__ = (
        UniqueConstraint("user_id", "razon_social_id", name="uq_user_razon_social"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=False
    )
    razon_social_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("razon_social.id"), nullable=False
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
    user = relationship(
        "User",
        foreign_keys=[user_id],
        lazy="selectin",
        overlaps="razon_social_assignments",
    )
    razon_social = relationship(
        "RazonSocial",
        foreign_keys=[razon_social_id],
        lazy="selectin",
        overlaps="user_assignments",
    )
    assigned_by_user = relationship("User", foreign_keys=[assigned_by], lazy="selectin")

    def __repr__(self) -> str:
        return f"<UserRazonSocial id={self.id} user_id={self.user_id} razon_social_id={self.razon_social_id}>"
