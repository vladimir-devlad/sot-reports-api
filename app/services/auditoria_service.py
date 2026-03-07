from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.auditoria_log import AuditoriaLog
from app.models.session_log import SessionLog
from app.schemas.auditoria_log import AuditoriaLogFilter
from app.schemas.session_log import SessionLogFilter
from app.utils.pagination import PaginationParams


# =============================================
# AUDITORIA LOGS
# =============================================
async def get_auditoria_logs(
    filters: AuditoriaLogFilter, pagination: PaginationParams, db: AsyncSession
) -> tuple[list[AuditoriaLog], int]:

    query = select(AuditoriaLog)

    # Filtros opcionales
    if filters.tabla_afectada:
        query = query.where(AuditoriaLog.tabla_afectada == filters.tabla_afectada)

    if filters.accion:
        query = query.where(AuditoriaLog.accion == filters.accion)

    if filters.user_id:
        query = query.where(AuditoriaLog.user_id == filters.user_id)

    if filters.razon_social_id:
        query = query.where(AuditoriaLog.razon_social_id == filters.razon_social_id)

    if filters.fecha_desde:
        query = query.where(AuditoriaLog.created_at >= filters.fecha_desde)

    if filters.fecha_hasta:
        query = query.where(AuditoriaLog.created_at <= filters.fecha_hasta)

    # Total para paginacion
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar_one()

    # Ordenar y paginar — mas reciente primero
    query = (
        query.order_by(AuditoriaLog.created_at.desc())
        .offset(pagination.offset)
        .limit(pagination.page_size)
    )

    result = await db.execute(query)
    logs = result.scalars().all()

    return list(logs), total


async def get_auditoria_log_by_id(log_id: int, db: AsyncSession) -> AuditoriaLog:
    from fastapi import HTTPException, status

    result = await db.execute(select(AuditoriaLog).where(AuditoriaLog.id == log_id))
    log = result.scalar_one_or_none()

    if log is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Log de auditoria con id {log_id} no encontrado",
        )

    return log


async def get_auditoria_resumen(db: AsyncSession) -> dict:
    """
    Resumen de actividad para el dashboard del administrador.
    Muestra conteos por tabla y por accion.
    """

    # Por tabla
    tabla_result = await db.execute(
        select(AuditoriaLog.tabla_afectada, func.count())
        .group_by(AuditoriaLog.tabla_afectada)
        .order_by(func.count().desc())
    )
    por_tabla = {row[0]: row[1] for row in tabla_result.fetchall()}

    # Por accion
    accion_result = await db.execute(
        select(AuditoriaLog.accion, func.count()).group_by(AuditoriaLog.accion)
    )
    por_accion = {row[0]: row[1] for row in accion_result.fetchall()}

    # Total general
    total_result = await db.execute(select(func.count()).select_from(AuditoriaLog))
    total = total_result.scalar_one()

    return {"total_logs": total, "por_tabla": por_tabla, "por_accion": por_accion}


# =============================================
# SESSION LOGS
# =============================================
async def get_session_logs(
    filters: SessionLogFilter, pagination: PaginationParams, db: AsyncSession
) -> tuple[list[SessionLog], int]:

    query = select(SessionLog)

    # Filtros opcionales
    if filters.actor_type:
        query = query.where(SessionLog.actor_type == filters.actor_type)

    if filters.actor_id:
        query = query.where(SessionLog.actor_id == filters.actor_id)

    if filters.evento:
        query = query.where(SessionLog.evento == filters.evento)

    if filters.ip_address:
        query = query.where(SessionLog.ip_address == filters.ip_address)

    if filters.fecha_desde:
        query = query.where(SessionLog.created_at >= filters.fecha_desde)

    if filters.fecha_hasta:
        query = query.where(SessionLog.created_at <= filters.fecha_hasta)

    # Total para paginacion
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar_one()

    # Ordenar y paginar — mas reciente primero
    query = (
        query.order_by(SessionLog.created_at.desc())
        .offset(pagination.offset)
        .limit(pagination.page_size)
    )

    result = await db.execute(query)
    logs = result.scalars().all()

    return list(logs), total


async def get_session_resumen(db: AsyncSession) -> dict:
    """
    Resumen de eventos de seguridad para
    el dashboard del administrador.
    """

    # Por evento
    evento_result = await db.execute(
        select(SessionLog.evento, func.count())
        .group_by(SessionLog.evento)
        .order_by(func.count().desc())
    )
    por_evento = {row[0]: row[1] for row in evento_result.fetchall()}

    # Por actor_type
    actor_result = await db.execute(
        select(SessionLog.actor_type, func.count()).group_by(SessionLog.actor_type)
    )
    por_actor = {row[0]: row[1] for row in actor_result.fetchall()}

    # Cuentas bloqueadas actualmente
    from app.models.razon_social import RazonSocial
    from app.models.user import User

    users_bloqueados_result = await db.execute(
        select(func.count()).where(User.is_blocked == True)
    )
    users_bloqueados = users_bloqueados_result.scalar_one()

    rs_bloqueados_result = await db.execute(
        select(func.count()).where(RazonSocial.is_blocked == True)
    )
    rs_bloqueados = rs_bloqueados_result.scalar_one()

    # IPs con mas intentos fallidos
    ip_result = await db.execute(
        select(SessionLog.ip_address, func.count())
        .where(SessionLog.evento.in_(["login_fail", "login_fail_blocked"]))
        .group_by(SessionLog.ip_address)
        .order_by(func.count().desc())
        .limit(10)
    )
    ips_sospechosas = [
        {"ip": row[0], "intentos": row[1]}
        for row in ip_result.fetchall()
        if row[0] is not None
    ]

    return {
        "por_evento": por_evento,
        "por_actor_type": por_actor,
        "users_bloqueados_actualmente": users_bloqueados,
        "razon_social_bloqueadas_actualmente": rs_bloqueados,
        "ips_sospechosas_top10": ips_sospechosas,
    }
