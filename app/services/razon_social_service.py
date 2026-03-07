# app/services/razon_social_service.py
from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.razon_social import RazonSocial
from app.models.user import User
from app.schemas.razon_social import (
    RazonSocialResetPassword,
    RazonSocialUnblock,
    RazonSocialUpdate,
)
from app.utils.pagination import PaginationParams
from app.utils.security import get_default_password_razon_social


# =============================================
# HELPERS
# =============================================
async def _get_razon_social_or_404(
    db: AsyncSession, razon_social_id: int
) -> RazonSocial:
    """Busca razon social por ID o lanza 404"""
    result = await db.execute(
        select(RazonSocial).where(RazonSocial.id == razon_social_id)
    )
    rs = result.scalar_one_or_none()
    if rs is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Razon social con id {razon_social_id} no encontrada",
        )
    return rs


# =============================================
# CRUD RAZON SOCIAL
# =============================================
async def get_razon_social(razon_social_id: int, db: AsyncSession) -> RazonSocial:
    return await _get_razon_social_or_404(db, razon_social_id)


async def get_razones_sociales(
    pagination: PaginationParams,
    db: AsyncSession,
    is_active: bool | None = None,
    is_blocked: bool | None = None,
    search: str | None = None,
) -> tuple[list[RazonSocial], int]:

    query = select(RazonSocial)

    # Filtros opcionales
    if is_active is not None:
        query = query.where(RazonSocial.is_active == is_active)

    if is_blocked is not None:
        query = query.where(RazonSocial.is_blocked == is_blocked)

    if search:
        query = query.where(
            (RazonSocial.name_razon_social.ilike(f"%{search}%"))
            | (RazonSocial.username_razon_social.ilike(f"%{search}%"))
        )

    # Total para paginacion
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar_one()

    # Paginacion
    query = (
        query.order_by(RazonSocial.name_razon_social)
        .offset(pagination.offset)
        .limit(pagination.page_size)
    )
    result = await db.execute(query)
    razones = result.scalars().all()

    return list(razones), total


async def update_razon_social(
    razon_social_id: int, data: RazonSocialUpdate, db: AsyncSession
) -> RazonSocial:
    rs = await _get_razon_social_or_404(db, razon_social_id)

    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(rs, field, value)

    return rs


async def unblock_razon_social(
    razon_social_id: int, data: RazonSocialUnblock, unblocked_by: User, db: AsyncSession
) -> RazonSocial:
    """Solo el administrador puede desbloquear manualmente"""
    rs = await _get_razon_social_or_404(db, razon_social_id)

    if not rs.is_blocked:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La razon social no esta bloqueada",
        )

    rs.is_blocked = False
    rs.failed_attempts = 0
    rs.blocked_at = None

    return rs


async def reset_password_razon_social(
    razon_social_id: int,
    data: RazonSocialResetPassword,
    reset_by: User,
    db: AsyncSession,
) -> RazonSocial:
    """Resetea contraseña al valor por defecto del .env"""
    rs = await _get_razon_social_or_404(db, razon_social_id)

    rs.password = get_default_password_razon_social()
    rs.must_change_password = True
    rs.password_changed_at = None

    return rs


# =============================================
# PENDIENTES DE PASSWORD (PENDING_HASH)
# =============================================
async def sync_pending_passwords(db: AsyncSession) -> int:
    """
    Busca razones sociales con password PENDING_HASH
    y les asigna el password por defecto del .env.
    Se llama al iniciar el API para asegurar consistencia
    con registros creados por el trigger antes de que
    el API haya procesado el hash.
    """
    result = await db.execute(
        select(RazonSocial).where(RazonSocial.password == "PENDING_HASH")
    )
    pending = result.scalars().all()

    default_password = get_default_password_razon_social()
    count = 0

    for rs in pending:
        rs.password = default_password
        rs.must_change_password = True
        count += 1

    if count > 0:
        await db.flush()

    return count
