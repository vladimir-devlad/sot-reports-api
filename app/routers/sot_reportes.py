# app/routers/sot_reportes.py
from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies.auth import verify_password_changed, verify_password_changed_rs
from app.dependencies.hierarchy import get_visible_razon_social_ids
from app.models.razon_social import RazonSocial
from app.models.user import User
from app.schemas.common import DataResponse, PaginatedResponse, PaginationMeta
from app.schemas.sot_reporte import SotReporteFilter, SotReporteResponse
from app.services.reporte_service import (
    get_reporte_by_id_razon_social,
    get_reporte_by_id_user,
    get_reportes_by_razon_social,
    get_reportes_by_user,
    get_resumen_by_razon_social,
    get_resumen_global,
)
from app.utils.pagination import PaginationParams, get_pagination

router = APIRouter(prefix="/reportes", tags=["SOT Reportes"])


# =============================================
# ENDPOINTS PARA USERS INTERNOS
# =============================================
@router.get("/internal", response_model=PaginatedResponse[SotReporteResponse])
async def list_reportes_internal(
    sot: Optional[str] = Query(default=None),
    pagination: PaginationParams = Depends(get_pagination),
    region: Optional[str] = Query(default=None),
    departamento: Optional[str] = Query(default=None),
    provincia: Optional[str] = Query(default=None),
    distrito: Optional[str] = Query(default=None),
    estado_sot: Optional[str] = Query(default=None),
    estado_agenda: Optional[str] = Query(default=None),
    tipo_trabajo: Optional[str] = Query(default=None),
    fecha_programada_desde: Optional[date] = Query(default=None),
    fecha_programada_hasta: Optional[date] = Query(default=None),
    fecha_carga_desde: Optional[date] = Query(default=None),
    fecha_carga_hasta: Optional[date] = Query(default=None),
    razon_social_id: Optional[int] = Query(default=None),
    current_user: User = Depends(verify_password_changed),
    visible_ids: list[int] = Depends(get_visible_razon_social_ids),
    db: AsyncSession = Depends(get_db),
):
    """
    Lista reportes para users internos.
    Filtrado automaticamente segun jerarquia del usuario.
    """
    filters = SotReporteFilter(
        region=region,
        departamento=departamento,
        provincia=provincia,
        distrito=distrito,
        estado_sot=estado_sot,
        estado_agenda=estado_agenda,
        tipo_trabajo=tipo_trabajo,
        fecha_programada_desde=fecha_programada_desde,
        fecha_programada_hasta=fecha_programada_hasta,
        fecha_carga_desde=fecha_carga_desde,
        fecha_carga_hasta=fecha_carga_hasta,
        razon_social_id=razon_social_id,
    )

    reportes, total = await get_reportes_by_user(
        current_user, visible_ids, filters, pagination, db
    )

    return PaginatedResponse(
        success=True,
        message="Reportes obtenidos correctamente",
        data=[SotReporteResponse.model_validate(r) for r in reportes],
        meta=PaginationMeta.build(total, pagination.page, pagination.page_size),
    )


@router.get("/internal/{reporte_id}", response_model=DataResponse[SotReporteResponse])
async def get_reporte_internal(
    reporte_id: int,
    current_user: User = Depends(verify_password_changed),
    visible_ids: list[int] = Depends(get_visible_razon_social_ids),
    db: AsyncSession = Depends(get_db),
):
    """Obtiene un reporte por ID para users internos."""
    reporte = await get_reporte_by_id_user(reporte_id, visible_ids, db)
    return DataResponse(
        success=True,
        message="Reporte obtenido correctamente",
        data=SotReporteResponse.model_validate(reporte),
    )


@router.get("/internal/resumen/global", response_model=DataResponse[dict])
async def resumen_global(
    current_user: User = Depends(verify_password_changed),
    visible_ids: list[int] = Depends(get_visible_razon_social_ids),
    db: AsyncSession = Depends(get_db),
):
    """Resumen global de reportes para users internos."""
    resumen = await get_resumen_global(visible_ids, db)
    return DataResponse(
        success=True, message="Resumen obtenido correctamente", data=resumen
    )


# =============================================
# ENDPOINTS PARA RAZON SOCIAL
# =============================================
@router.get("/external", response_model=PaginatedResponse[SotReporteResponse])
async def list_reportes_external(
    sot: Optional[str] = Query(default=None),
    pagination: PaginationParams = Depends(get_pagination),
    region: Optional[str] = Query(default=None),
    departamento: Optional[str] = Query(default=None),
    estado_sot: Optional[str] = Query(default=None),
    estado_agenda: Optional[str] = Query(default=None),
    tipo_trabajo: Optional[str] = Query(default=None),
    fecha_programada_desde: Optional[date] = Query(default=None),
    fecha_programada_hasta: Optional[date] = Query(default=None),
    fecha_carga_desde: Optional[date] = Query(default=None),
    fecha_carga_hasta: Optional[date] = Query(default=None),
    current_rs: RazonSocial = Depends(verify_password_changed_rs),
    db: AsyncSession = Depends(get_db),
):
    """
    Lista reportes para razon social autenticada.
    Solo ve sus propios registros.
    """
    filters = SotReporteFilter(
        sot=sot,
        region=region,
        departamento=departamento,
        estado_sot=estado_sot,
        estado_agenda=estado_agenda,
        tipo_trabajo=tipo_trabajo,
        fecha_programada_desde=fecha_programada_desde,
        fecha_programada_hasta=fecha_programada_hasta,
        fecha_carga_desde=fecha_carga_desde,
        fecha_carga_hasta=fecha_carga_hasta,
    )

    reportes, total = await get_reportes_by_razon_social(
        current_rs.id, filters, pagination, db
    )

    return PaginatedResponse(
        success=True,
        message="Reportes obtenidos correctamente",
        data=[SotReporteResponse.model_validate(r) for r in reportes],
        meta=PaginationMeta.build(total, pagination.page, pagination.page_size),
    )


@router.get("/external/{reporte_id}", response_model=DataResponse[SotReporteResponse])
async def get_reporte_external(
    reporte_id: int,
    current_rs: RazonSocial = Depends(verify_password_changed_rs),
    db: AsyncSession = Depends(get_db),
):
    """Obtiene un reporte por ID para razon social."""
    reporte = await get_reporte_by_id_razon_social(reporte_id, current_rs.id, db)
    return DataResponse(
        success=True,
        message="Reporte obtenido correctamente",
        data=SotReporteResponse.model_validate(reporte),
    )


@router.get("/external/resumen/mi-pdv", response_model=DataResponse[dict])
async def resumen_mi_pdv(
    current_rs: RazonSocial = Depends(verify_password_changed_rs),
    db: AsyncSession = Depends(get_db),
):
    """Resumen de reportes para razon social autenticada."""
    resumen = await get_resumen_by_razon_social(current_rs.id, db)
    return DataResponse(
        success=True, message="Resumen obtenido correctamente", data=resumen
    )
