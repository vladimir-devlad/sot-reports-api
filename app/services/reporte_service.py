# app/services/reporte_service.py
from fastapi import HTTPException, status
from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.sot_reporte import SotReporte
from app.models.user import User
from app.schemas.sot_reporte import SotReporteFilter
from app.utils.pagination import PaginationParams


# =============================================
# HELPERS
# =============================================
def _apply_filters(query, filters: SotReporteFilter):
    """Aplica filtros opcionales a la query de sot_reportes"""

    if filters.sot:  # ← agregar
        query = query.where(SotReporte.sot.ilike(f"%{filters.sot}%"))
    if filters.region:
        query = query.where(SotReporte.region.ilike(f"%{filters.region}%"))
    if filters.departamento:
        query = query.where(SotReporte.departamento.ilike(f"%{filters.departamento}%"))
    if filters.provincia:
        query = query.where(SotReporte.provincia.ilike(f"%{filters.provincia}%"))
    if filters.distrito:
        query = query.where(SotReporte.distrito.ilike(f"%{filters.distrito}%"))
    if filters.estado_sot:
        query = query.where(SotReporte.estado_sot.ilike(f"%{filters.estado_sot}%"))
    if filters.estado_agenda:
        query = query.where(
            SotReporte.estado_agenda.ilike(f"%{filters.estado_agenda}%")
        )
    if filters.tipo_trabajo:
        query = query.where(SotReporte.tipo_trabajo.ilike(f"%{filters.tipo_trabajo}%"))
    if filters.fecha_programada_desde:
        query = query.where(
            SotReporte.fecha_programada >= filters.fecha_programada_desde
        )
    if filters.fecha_programada_hasta:
        query = query.where(
            SotReporte.fecha_programada <= filters.fecha_programada_hasta
        )
    if filters.fecha_carga_desde:
        query = query.where(SotReporte.fecha_carga >= filters.fecha_carga_desde)
    if filters.fecha_carga_hasta:
        query = query.where(SotReporte.fecha_carga <= filters.fecha_carga_hasta)
    if filters.razon_social_id:
        query = query.where(SotReporte.razon_social_id == filters.razon_social_id)

    return query


# =============================================
# CONSULTAS PARA USERS INTERNOS
# =============================================
async def get_reportes_by_user(
    current_user: User,
    visible_ids: list[int],
    filters: SotReporteFilter,
    pagination: PaginationParams,
    db: AsyncSession,
) -> tuple[list[SotReporte], int]:

    if not visible_ids:
        return [], 0

    query = select(SotReporte).where(SotReporte.razon_social_id.in_(visible_ids))
    query = _apply_filters(query, filters)

    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar_one()

    query = (
        query.order_by(SotReporte.fecha_carga.desc(), SotReporte.id.desc())
        .offset(pagination.offset)
        .limit(pagination.page_size)
    )
    result = await db.execute(query)
    return list(result.scalars().all()), total


async def get_reporte_by_id_user(
    reporte_id: int, visible_ids: list[int], db: AsyncSession
) -> SotReporte:

    result = await db.execute(
        select(SotReporte).where(
            and_(
                SotReporte.id == reporte_id, SotReporte.razon_social_id.in_(visible_ids)
            )
        )
    )
    reporte = result.scalar_one_or_none()

    if reporte is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Reporte no encontrado o sin acceso",
        )
    return reporte


# =============================================
# CONSULTAS PARA RAZON SOCIAL
# =============================================
async def get_reportes_by_razon_social(
    razon_social_id: int,
    filters: SotReporteFilter,
    pagination: PaginationParams,
    db: AsyncSession,
) -> tuple[list[SotReporte], int]:

    query = select(SotReporte).where(SotReporte.razon_social_id == razon_social_id)
    query = _apply_filters(query, filters)

    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar_one()

    query = (
        query.order_by(SotReporte.fecha_carga.desc(), SotReporte.id.desc())
        .offset(pagination.offset)
        .limit(pagination.page_size)
    )
    result = await db.execute(query)
    return list(result.scalars().all()), total


async def get_reporte_by_id_razon_social(
    reporte_id: int, razon_social_id: int, db: AsyncSession
) -> SotReporte:

    result = await db.execute(
        select(SotReporte).where(
            and_(
                SotReporte.id == reporte_id,
                SotReporte.razon_social_id == razon_social_id,
            )
        )
    )
    reporte = result.scalar_one_or_none()

    if reporte is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Reporte no encontrado o sin acceso",
        )
    return reporte


# =============================================
# RESUMEN / ESTADISTICAS
# =============================================
async def get_resumen_by_razon_social(razon_social_id: int, db: AsyncSession) -> dict:

    total_result = await db.execute(
        select(func.count()).where(SotReporte.razon_social_id == razon_social_id)
    )
    total = total_result.scalar_one()

    estado_result = await db.execute(
        select(SotReporte.estado_sot, func.count())
        .where(SotReporte.razon_social_id == razon_social_id)
        .group_by(SotReporte.estado_sot)
    )
    por_estado = {row[0]: row[1] for row in estado_result.fetchall()}

    region_result = await db.execute(
        select(SotReporte.region, func.count())
        .where(SotReporte.razon_social_id == razon_social_id)
        .group_by(SotReporte.region)
    )
    por_region = {row[0]: row[1] for row in region_result.fetchall()}

    ultima_carga_result = await db.execute(
        select(func.max(SotReporte.fecha_carga)).where(
            SotReporte.razon_social_id == razon_social_id
        )
    )
    ultima_carga = ultima_carga_result.scalar_one()

    return {
        "total_registros": total,
        "por_estado_sot": por_estado,
        "por_region": por_region,
        "ultima_fecha_carga": ultima_carga,
    }


async def get_resumen_global(visible_ids: list[int], db: AsyncSession) -> dict:

    if not visible_ids:
        return {
            "total_registros": 0,
            "total_razones_sociales": 0,
            "por_estado_sot": {},
            "por_region": {},
            "ultima_fecha_carga": None,
        }

    total_result = await db.execute(
        select(func.count()).where(SotReporte.razon_social_id.in_(visible_ids))
    )
    total = total_result.scalar_one()

    rs_result = await db.execute(
        select(func.count(SotReporte.razon_social_id.distinct())).where(
            SotReporte.razon_social_id.in_(visible_ids)
        )
    )
    total_rs = rs_result.scalar_one()

    estado_result = await db.execute(
        select(SotReporte.estado_sot, func.count())
        .where(SotReporte.razon_social_id.in_(visible_ids))
        .group_by(SotReporte.estado_sot)
    )
    por_estado = {row[0]: row[1] for row in estado_result.fetchall()}

    region_result = await db.execute(
        select(SotReporte.region, func.count())
        .where(SotReporte.razon_social_id.in_(visible_ids))
        .group_by(SotReporte.region)
    )
    por_region = {row[0]: row[1] for row in region_result.fetchall()}

    ultima_carga_result = await db.execute(
        select(func.max(SotReporte.fecha_carga)).where(
            SotReporte.razon_social_id.in_(visible_ids)
        )
    )
    ultima_carga = ultima_carga_result.scalar_one()

    return {
        "total_registros": total,
        "total_razones_sociales": total_rs,
        "por_estado_sot": por_estado,
        "por_region": por_region,
        "ultima_fecha_carga": ultima_carga,
    }
