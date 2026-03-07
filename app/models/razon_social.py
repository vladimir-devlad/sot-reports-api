# app/models/razon_social.py
from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.database import Base


class RazonSocial(Base):
    __tablename__ = "razon_social"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name_razon_social: Mapped[str] = mapped_column(
        String(255), nullable=False, unique=True
    )
    username_razon_social: Mapped[Optional[str]] = mapped_column(
        String(150), unique=True, nullable=True
    )
    password: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    must_change_password: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True
    )
    failed_attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_blocked: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    blocked_at: Mapped[Optional[datetime]] = mapped_column(nullable=True)
    last_login: Mapped[Optional[datetime]] = mapped_column(nullable=True)
    password_changed_at: Mapped[Optional[datetime]] = mapped_column(nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        nullable=False, server_default=func.now()
    )

    # =============================================
    # RELACIONES
    # =============================================
    user_assignments = relationship(
        "UserRazonSocial",
        foreign_keys="UserRazonSocial.razon_social_id",
        lazy="selectin",
    )
    reportes = relationship(
        "SotReporte", foreign_keys="SotReporte.razon_social_id", lazy="selectin"
    )

    def __repr__(self) -> str:
        return f"<RazonSocial id={self.id} name={self.name_razon_social}>"
