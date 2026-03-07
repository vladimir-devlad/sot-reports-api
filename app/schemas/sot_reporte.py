from datetime import date, datetime, time
from typing import Optional

from pydantic import BaseModel

from app.schemas.razon_social import RazonSocialSummary


# =============================================
# RESPONSE
# =============================================
class SotReporteResponse(BaseModel):
    id: int
    razon_social_id: Optional[int]
    sot: Optional[str]
    fecha_fecgensot: Optional[date]
    hora_fecgensot: Optional[time]
    proceso: Optional[str]
    tipo_trabajo: Optional[str]
    sub_tipo_orden: Optional[str]
    estado_sot: Optional[str]
    estado_agenda: Optional[str]
    fecha_programada: Optional[date]
    region: Optional[str]
    departamento: Optional[str]
    provincia: Optional[str]
    distrito: Optional[str]
    franja: Optional[str]
    lugar_venta: Optional[str]
    tipopuntoventa: Optional[str]
    tipo_pdv: Optional[str]
    pdv_region: Optional[str]
    codusu: Optional[str]
    cargo: Optional[str]
    area: Optional[str]
    direccion: Optional[str]
    confirmacion: Optional[str]
    tipo_venta: Optional[str]
    tipo_programacion: Optional[str]
    dilacion_dias: Optional[int]
    dilacion: Optional[str]
    usuario_venta: Optional[str]
    ovenc_codigo: Optional[str]
    fecha_carga: Optional[date]
    pdv_razon_social: Optional[str]
    created_at: datetime
    updated_at: datetime
    razon_social: Optional[RazonSocialSummary] = None
    anotaciones: Optional[str] = None
    contrata_asignada: Optional[str] = None
    fecha_ejecucion: Optional[date] = None
    fecha_rechazo: Optional[date] = None

    class Config:
        from_attributes = True


# =============================================
# FILTROS para consultas
# =============================================
class SotReporteFilter(BaseModel):
    sot: Optional[str] = None
    region: Optional[str] = None
    departamento: Optional[str] = None
    provincia: Optional[str] = None
    distrito: Optional[str] = None
    estado_sot: Optional[str] = None
    estado_agenda: Optional[str] = None
    tipo_trabajo: Optional[str] = None
    fecha_programada_desde: Optional[date] = None
    fecha_programada_hasta: Optional[date] = None
    fecha_carga_desde: Optional[date] = None
    fecha_carga_hasta: Optional[date] = None
    razon_social_id: Optional[int] = None
