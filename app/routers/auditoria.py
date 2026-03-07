# app/routers/auditoria.py
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies.roles import require_admin
from app.models.user import User
from app.schemas.auditoria_log import AuditoriaLogFilter, AuditoriaLogResponse
from app.schemas.common import DataResponse, PaginatedResponse, PaginationMeta
from app.schemas.session_log import SessionLogFilter, SessionLogResponse
from app.services.auditoria_service import (
    get_auditoria_log_by_id,
    get_auditoria_logs,
    get_auditoria_resumen,
    get_session_logs,
    get_session_resumen,
)
from app.utils.pagination import PaginationParams, get_pagination

router = APIRouter(prefix="/auditoria", tags=["Auditoria"])


# =============================================
# AUDITORIA LOGS
# =============================================
@router.get("/logs", response_model=PaginatedResponse[AuditoriaLogResponse])
async def list_auditoria_logs(
    pagination: PaginationParams = Depends(get_pagination),
    tabla_afectada: Optional[str] = Query(default=None),
    accion: Optional[str] = Query(default=None),
    user_id: Optional[int] = Query(default=None),
    razon_social_id: Optional[int] = Query(default=None),
    fecha_desde: Optional[datetime] = Query(default=None),
    fecha_hasta: Optional[datetime] = Query(default=None),
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Lista logs de auditoria con filtros. Solo administrador."""
    filters = AuditoriaLogFilter(
        tabla_afectada=tabla_afectada,
        accion=accion,
        user_id=user_id,
        razon_social_id=razon_social_id,
        fecha_desde=fecha_desde,
        fecha_hasta=fecha_hasta,
    )

    logs, total = await get_auditoria_logs(filters, pagination, db)

    return PaginatedResponse(
        success=True,
        message="Logs de auditoria obtenidos correctamente",
        data=[AuditoriaLogResponse.model_validate(l) for l in logs],
        meta=PaginationMeta.build(total, pagination.page, pagination.page_size),
    )


@router.get("/logs/{log_id}", response_model=DataResponse[AuditoriaLogResponse])
async def get_auditoria_log(
    log_id: int,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Obtiene un log de auditoria por ID. Solo administrador."""
    log = await get_auditoria_log_by_id(log_id, db)
    return DataResponse(
        success=True,
        message="Log obtenido correctamente",
        data=AuditoriaLogResponse.model_validate(log),
    )


@router.get("/logs/resumen/general", response_model=DataResponse[dict])
async def resumen_auditoria(
    current_user: User = Depends(require_admin), db: AsyncSession = Depends(get_db)
):
    """Resumen de actividad de auditoria. Solo administrador."""
    resumen = await get_auditoria_resumen(db)
    return DataResponse(
        success=True,
        message="Resumen de auditoria obtenido correctamente",
        data=resumen,
    )


# =============================================
# SESSION LOGS
# =============================================
@router.get("/sessions", response_model=PaginatedResponse[SessionLogResponse])
async def list_session_logs(
    pagination: PaginationParams = Depends(get_pagination),
    actor_type: Optional[str] = Query(default=None),
    actor_id: Optional[int] = Query(default=None),
    evento: Optional[str] = Query(default=None),
    ip_address: Optional[str] = Query(default=None),
    fecha_desde: Optional[datetime] = Query(default=None),
    fecha_hasta: Optional[datetime] = Query(default=None),
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Lista logs de sesiones y seguridad. Solo administrador."""
    filters = SessionLogFilter(
        actor_type=actor_type,
        actor_id=actor_id,
        evento=evento,
        ip_address=ip_address,
        fecha_desde=fecha_desde,
        fecha_hasta=fecha_hasta,
    )

    logs, total = await get_session_logs(filters, pagination, db)

    return PaginatedResponse(
        success=True,
        message="Logs de sesion obtenidos correctamente",
        data=[SessionLogResponse.model_validate(l) for l in logs],
        meta=PaginationMeta.build(total, pagination.page, pagination.page_size),
    )


@router.get("/sessions/resumen/seguridad", response_model=DataResponse[dict])
async def resumen_seguridad(
    current_user: User = Depends(require_admin), db: AsyncSession = Depends(get_db)
):
    """Resumen de eventos de seguridad. Solo administrador."""
    resumen = await get_session_resumen(db)
    return DataResponse(
        success=True,
        message="Resumen de seguridad obtenido correctamente",
        data=resumen,
    )
