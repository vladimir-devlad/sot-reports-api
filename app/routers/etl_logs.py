# app/routers/etl_logs.py
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Security, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies.roles import require_admin
from app.models.user import User
from app.schemas.common import DataResponse, PaginatedResponse, PaginationMeta
from app.schemas.etl_log import EtlLogFilter, EtlLogResponse
from app.services.etl_log_service import (
    get_etl_log_by_id,
    get_etl_logs,
    get_ultima_carga,
)
from app.utils.pagination import PaginationParams, get_pagination
from app.utils.security import decode_token_razon_social, decode_token_user

router = APIRouter(prefix="/etl-logs", tags=["ETL Logs"])
security_scheme = HTTPBearer(auto_error=False)


@router.get("", response_model=PaginatedResponse[EtlLogResponse])
async def list_etl_logs(
    pagination: PaginationParams = Depends(get_pagination),
    estado: Optional[str] = Query(default=None),
    fecha_desde: Optional[datetime] = Query(default=None),
    fecha_hasta: Optional[datetime] = Query(default=None),
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Lista todos los logs de carga ETL. Solo administrador."""
    filters = EtlLogFilter(
        estado=estado, fecha_desde=fecha_desde, fecha_hasta=fecha_hasta
    )
    logs, total = await get_etl_logs(filters, pagination, db)
    return PaginatedResponse(
        success=True,
        message="ETL logs obtenidos correctamente",
        data=[EtlLogResponse.model_validate(l) for l in logs],
        meta=PaginationMeta.build(total, pagination.page, pagination.page_size),
    )


@router.get("/ultima-carga", response_model=DataResponse[EtlLogResponse])
async def ultima_carga(
    credentials: HTTPAuthorizationCredentials = Security(security_scheme),
    db: AsyncSession = Depends(get_db),
):
    """
    Retorna la ultima carga ETL completada exitosamente.
    Disponible para usuarios internos Y razones sociales autenticadas.
    """
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Token requerido"
        )

    token = credentials.credentials

    # Intentar decodificar como usuario interno o razon social
    actor = None
    try:
        actor = decode_token_user(token)
    except Exception:
        pass

    if actor is None:
        try:
            actor = decode_token_razon_social(token)
        except Exception:
            pass

    if actor is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Token invalido o expirado"
        )

    log = await get_ultima_carga(db)

    if log is None:
        return DataResponse(
            success=True, message="No hay cargas ETL registradas aun", data=None
        )

    return DataResponse(
        success=True,
        message="Ultima carga ETL obtenida correctamente",
        data=EtlLogResponse.model_validate(log),
    )


@router.get("/{log_id}", response_model=DataResponse[EtlLogResponse])
async def get_one(
    log_id: int,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Obtiene un ETL log por ID. Solo administrador."""
    log = await get_etl_log_by_id(log_id, db)
    return DataResponse(
        success=True,
        message="ETL log obtenido correctamente",
        data=EtlLogResponse.model_validate(log),
    )
