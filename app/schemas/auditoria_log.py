from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel


# =============================================
# RESPONSE
# =============================================
class AuditoriaLogResponse(BaseModel):
    id: int
    tabla_afectada: str
    accion: str
    registro_id: Optional[int]
    datos_anteriores: Optional[Any]
    datos_nuevos: Optional[Any]
    user_id: Optional[int]
    razon_social_id: Optional[int]
    ip_address: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


# =============================================
# FILTROS para consultas
# =============================================
class AuditoriaLogFilter(BaseModel):
    tabla_afectada: Optional[str] = None
    accion: Optional[str] = None
    user_id: Optional[int] = None
    razon_social_id: Optional[int] = None
    fecha_desde: Optional[datetime] = None
    fecha_hasta: Optional[datetime] = None
