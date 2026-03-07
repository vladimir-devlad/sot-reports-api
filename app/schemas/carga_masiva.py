# app/schemas/carga_masiva.py
from typing import Optional

from pydantic import BaseModel


class FilaResultado(BaseModel):
    hoja: str
    fila: int
    estado: str  # "ok", "error", "omitido"
    mensaje: str
    username: Optional[str] = None


class CargaMasivaResponse(BaseModel):
    success: bool
    message: str
    total_procesados: int
    total_exitosos: int
    total_errores: int
    detalle: list[FilaResultado] = []
