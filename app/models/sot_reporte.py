# app/models/sot_reporte.py
from datetime import date, datetime, time
from typing import Optional

from sqlalchemy import Date, ForeignKey, Integer, Numeric, String, Text, Time
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.database import Base


class SotReporte(Base):
    __tablename__ = "sot_reportes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    razon_social_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("razon_social.id"), nullable=True
    )
    sot: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    fecha_fecgensot: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    hora_fecgensot: Mapped[Optional[time]] = mapped_column(Time, nullable=True)
    proceso: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    tipo_trabajo: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    sub_tipo_orden: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    estado_sot: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    estado_agenda: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    fecha_programada: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    region: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    departamento: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    provincia: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    distrito: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    franja: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    lugar_venta: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    tipopuntoventa: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    tipo_pdv: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    pdv_region: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    codusu: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    cargo: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    area: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    direccion: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    confirmacion: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    tipo_venta: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    tipo_programacion: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    dilacion_dias: Mapped[Optional[int]] = mapped_column(Numeric, nullable=True)
    dilacion: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    usuario_venta: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    ovenc_codigo: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    fecha_carga: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    pdv_razon_social: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        nullable=False, server_default=func.now()
    )
    anotaciones: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    contrata_asignada: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    fecha_ejecucion: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    fecha_rechazo: Mapped[Optional[date]] = mapped_column(Date, nullable=True)

    # =============================================
    # RELACIONES
    # =============================================
    razon_social = relationship(
        "RazonSocial",
        foreign_keys=[razon_social_id],
        lazy="selectin",
        overlaps="reportes",
    )

    def __repr__(self) -> str:
        return f"<SotReporte id={self.id} sot={self.sot} razon_social_id={self.razon_social_id}>"
