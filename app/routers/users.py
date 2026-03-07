# app/routers/users.py
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies.roles import require_admin
from app.models.user import User
from app.schemas.common import DataResponse, PaginatedResponse, PaginationMeta
from app.schemas.user import UserCreate, UserResponse, UserUnblock, UserUpdate
from app.services.user_service import (
    create_user,
    delete_user,
    get_user,
    get_users,
    reset_password_user,
    unblock_user,
    update_user,
)
from app.utils.pagination import PaginationParams, get_pagination

router = APIRouter(prefix="/users", tags=["Users"])


@router.post("", response_model=DataResponse[UserResponse])
async def create(
    data: UserCreate,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Crea un usuario interno. Solo administrador."""
    user = await create_user(data, current_user, db)
    return DataResponse(
        success=True,
        message="Usuario creado correctamente",
        data=UserResponse.model_validate(user),
    )


@router.get("", response_model=PaginatedResponse[UserResponse])
async def list_users(
    pagination: PaginationParams = Depends(get_pagination),
    is_active: Optional[bool] = Query(default=None),
    role_id: Optional[int] = Query(default=None),
    search: Optional[str] = Query(default=None),
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Lista usuarios internos con filtros. Solo administrador."""
    users, total = await get_users(pagination, db, is_active, role_id, search)
    return PaginatedResponse(
        success=True,
        message="Usuarios obtenidos correctamente",
        data=[UserResponse.model_validate(u) for u in users],
        meta=PaginationMeta.build(total, pagination.page, pagination.page_size),
    )


@router.get("/{user_id}", response_model=DataResponse[UserResponse])
async def get_one(
    user_id: int,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Obtiene un usuario por ID. Solo administrador."""
    user = await get_user(user_id, db)
    return DataResponse(
        success=True,
        message="Usuario obtenido correctamente",
        data=UserResponse.model_validate(user),
    )


@router.patch("/{user_id}", response_model=DataResponse[UserResponse])
async def update(
    user_id: int,
    data: UserUpdate,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Actualiza un usuario. Solo administrador."""
    user = await update_user(user_id, data, db)
    return DataResponse(
        success=True,
        message="Usuario actualizado correctamente",
        data=UserResponse.model_validate(user),
    )


@router.delete("/{user_id}", response_model=DataResponse[None])
async def delete(
    user_id: int,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Desactiva un usuario (soft delete). Solo administrador."""
    await delete_user(user_id, db)
    return DataResponse(success=True, message="Usuario desactivado correctamente")


@router.post("/{user_id}/unblock", response_model=DataResponse[UserResponse])
async def unblock(
    user_id: int,
    data: UserUnblock,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Desbloquea manualmente un usuario. Solo administrador."""
    user = await unblock_user(user_id, data, current_user, db)
    return DataResponse(
        success=True,
        message="Usuario desbloqueado correctamente",
        data=UserResponse.model_validate(user),
    )


@router.post("/{user_id}/reset-password", response_model=DataResponse[None])
async def reset_password(
    user_id: int,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Resetea contraseña al valor por defecto. Solo administrador."""
    await reset_password_user(user_id, current_user, db)
    return DataResponse(success=True, message="Contraseña reseteada correctamente")
