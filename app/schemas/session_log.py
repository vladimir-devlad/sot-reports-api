from datetime import datetime
from typing import Optional

from pydantic import BaseModel


# =============================================
# RESPONSE
# =============================================
class SessionLogResponse(BaseModel):
    id: int
    actor_type: str
    actor_id: int
    evento: str
    ip_address: Optional[str]
    user_agent: Optional[str]
    intentos_fallidos: Optional[int]
    created_at: datetime

    class Config:
        from_attributes = True


# =============================================
# FILTROS para consultas
# =============================================
class SessionLogFilter(BaseModel):
    actor_type: Optional[str] = None
    actor_id: Optional[int] = None
    evento: Optional[str] = None
    ip_address: Optional[str] = None
    fecha_desde: Optional[datetime] = None
    fecha_hasta: Optional[datetime] = None
