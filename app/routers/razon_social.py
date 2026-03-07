# app/routers/razon_social.py
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies.roles import require_admin
from app.models.user import User
from app.schemas.common import DataResponse, PaginatedResponse, PaginationMeta
from app.schemas.razon_social import (
    RazonSocialResetPassword,
    RazonSocialResponse,
    RazonSocialUnblock,
    RazonSocialUpdate,
)
from app.services.razon_social_service import (
    get_razon_social,
    get_razones_sociales,
    reset_password_razon_social,
    unblock_razon_social,
    update_razon_social,
)
from app.utils.pagination import PaginationParams, get_pagination

router = APIRouter(prefix="/razon-social", tags=["Razon Social"])


@router.get("", response_model=PaginatedResponse[RazonSocialResponse])
async def list_razones(
    pagination: PaginationParams = Depends(get_pagination),
    is_active: Optional[bool] = Query(default=None),
    is_blocked: Optional[bool] = Query(default=None),
    search: Optional[str] = Query(default=None),
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Lista razones sociales con filtros. Solo administrador."""
    items, total = await get_razones_sociales(
        pagination, db, is_active, is_blocked, search
    )
    return PaginatedResponse(
        success=True,
        message="Razones sociales obtenidas correctamente",
        data=[RazonSocialResponse.model_validate(i) for i in items],
        meta=PaginationMeta.build(total, pagination.page, pagination.page_size),
    )


@router.get("/{razon_social_id}", response_model=DataResponse[RazonSocialResponse])
async def get_one(
    razon_social_id: int,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Obtiene una razon social por ID. Solo administrador."""
    rs = await get_razon_social(razon_social_id, db)
    return DataResponse(
        success=True,
        message="Razon social obtenida correctamente",
        data=RazonSocialResponse.model_validate(rs),
    )


@router.patch("/{razon_social_id}", response_model=DataResponse[RazonSocialResponse])
async def update(
    razon_social_id: int,
    data: RazonSocialUpdate,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Actualiza estado de una razon social. Solo administrador."""
    rs = await update_razon_social(razon_social_id, data, db)
    return DataResponse(
        success=True,
        message="Razon social actualizada correctamente",
        data=RazonSocialResponse.model_validate(rs),
    )


@router.post(
    "/{razon_social_id}/unblock", response_model=DataResponse[RazonSocialResponse]
)
async def unblock(
    razon_social_id: int,
    data: RazonSocialUnblock,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Desbloquea manualmente una razon social. Solo administrador."""
    rs = await unblock_razon_social(razon_social_id, data, current_user, db)
    return DataResponse(
        success=True,
        message="Razon social desbloqueada correctamente",
        data=RazonSocialResponse.model_validate(rs),
    )


@router.post("/{razon_social_id}/reset-password", response_model=DataResponse[None])
async def reset_password(
    razon_social_id: int,
    data: RazonSocialResetPassword,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Resetea contraseña al valor por defecto. Solo administrador."""
    await reset_password_razon_social(razon_social_id, data, current_user, db)
    return DataResponse(success=True, message="Contraseña reseteada correctamente")
