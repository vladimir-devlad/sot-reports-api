# app/services/etl_log_service.py
from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.etl_log import EtlLog
from app.schemas.etl_log import EtlLogFilter
from app.utils.pagination import PaginationParams


async def get_etl_logs(
    filters: EtlLogFilter, pagination: PaginationParams, db: AsyncSession
) -> tuple[list[EtlLog], int]:

    query = select(EtlLog)

    if filters.estado:
        query = query.where(EtlLog.estado == filters.estado)

    if filters.fecha_desde:
        query = query.where(EtlLog.iniciado_at >= filters.fecha_desde)

    if filters.fecha_hasta:
        query = query.where(EtlLog.iniciado_at <= filters.fecha_hasta)

    count_result = await db.execute(select(func.count()).select_from(query.subquery()))
    total = count_result.scalar_one()

    query = (
        query.order_by(EtlLog.iniciado_at.desc())
        .offset(pagination.offset)
        .limit(pagination.page_size)
    )

    result = await db.execute(query)
    return list(result.scalars().all()), total


async def get_ultima_carga(db: AsyncSession) -> EtlLog | None:
    """Retorna el ultimo ETL completado exitosamente"""
    result = await db.execute(
        select(EtlLog)
        .where(EtlLog.estado == "completado")
        .order_by(EtlLog.iniciado_at.desc())
        .limit(1)
    )
    return result.scalar_one_or_none()


async def get_etl_log_by_id(log_id: int, db: AsyncSession) -> EtlLog:
    result = await db.execute(select(EtlLog).where(EtlLog.id == log_id))
    log = result.scalar_one_or_none()

    if log is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"ETL log con id {log_id} no encontrado",
        )
    return log
