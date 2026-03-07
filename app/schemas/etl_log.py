from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class EtlLogResponse(BaseModel):
    id: int
    total_registros: int
    registros_nuevos_razon_social: int
    iniciado_at: datetime
    finalizado_at: Optional[datetime]
    estado: str

    class Config:
        from_attributes = True


class EtlLogFilter(BaseModel):
    estado: Optional[str] = None
    fecha_desde: Optional[datetime] = None
    fecha_hasta: Optional[datetime] = None
