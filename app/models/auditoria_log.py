# app/models/auditoria_log.py
from datetime import datetime
from typing import Any, Optional

from sqlalchemy import BigInteger, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.database import Base


class AuditoriaLog(Base):
    __tablename__ = "auditoria_logs"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, index=True)
    tabla_afectada: Mapped[str] = mapped_column(String(100), nullable=False)
    accion: Mapped[str] = mapped_column(String(10), nullable=False)
    registro_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    datos_anteriores: Mapped[Optional[Any]] = mapped_column(JSONB, nullable=True)
    datos_nuevos: Mapped[Optional[Any]] = mapped_column(JSONB, nullable=True)
    user_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=True
    )
    razon_social_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("razon_social.id"), nullable=True
    )
    ip_address: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        nullable=False, server_default=func.now()
    )

    # =============================================
    # RELACIONES
    # =============================================
    user = relationship("User", foreign_keys=[user_id], lazy="selectin")
    razon_social = relationship(
        "RazonSocial", foreign_keys=[razon_social_id], lazy="selectin"
    )

    def __repr__(self) -> str:
        return f"<AuditoriaLog id={self.id} tabla={self.tabla_afectada} accion={self.accion}>"
