# app/models/user.py
from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    middle_name: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    second_last_name: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    username: Mapped[Optional[str]] = mapped_column(
        String(150), unique=True, nullable=True
    )
    password: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    role_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("roles.id"), nullable=False
    )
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
    role = relationship("Role", backref="users", lazy="selectin")
    emails = relationship(
        "UserEmail", backref="user", lazy="selectin", cascade="all, delete-orphan"
    )
    phones = relationship(
        "UserPhone", backref="user", lazy="selectin", cascade="all, delete-orphan"
    )
    subordinates = relationship(
        "UserHierarchy", foreign_keys="UserHierarchy.parent_user_id", lazy="selectin"
    )
    superiors = relationship(
        "UserHierarchy", foreign_keys="UserHierarchy.child_user_id", lazy="selectin"
    )
    razon_social_assignments = relationship(
        "UserRazonSocial", foreign_keys="UserRazonSocial.user_id", lazy="selectin"
    )

    def __repr__(self) -> str:
        return f"<User id={self.id} username={self.username} role={self.role_id}>"
