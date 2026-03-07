# app/routers/user_razon_social.py
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies.roles import require_admin
from app.models.user import User
from app.models.user_razon_social import UserRazonSocial
from app.schemas.common import DataResponse, PaginatedResponse, PaginationMeta
from app.schemas.user_razon_social import (
    UserRazonSocialCreate,
    UserRazonSocialResponse,
    UserRazonSocialUpdate,
)
from app.utils.pagination import PaginationParams, get_pagination

router = APIRouter(prefix="/user-razon-social", tags=["User Razon Social"])


@router.post("", response_model=DataResponse[UserRazonSocialResponse])
async def assign(
    data: UserRazonSocialCreate,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Asigna razon social a un usuario. Solo administrador."""

    # Verificar si ya existe
    result = await db.execute(
        select(UserRazonSocial).where(
            UserRazonSocial.user_id == data.user_id,
            UserRazonSocial.razon_social_id == data.razon_social_id,
        )
    )
    existing = result.scalar_one_or_none()

    if existing:
        if existing.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="La asignacion ya existe",
            )
        # Reactivar si estaba inactiva
        existing.is_active = True
        existing.assigned_by = current_user.id
        return DataResponse(
            success=True,
            message="Asignacion reactivada correctamente",
            data=UserRazonSocialResponse.model_validate(existing),
        )

    assignment = UserRazonSocial(
        user_id=data.user_id,
        razon_social_id=data.razon_social_id,
        assigned_by=current_user.id,
    )
    db.add(assignment)
    await db.flush()

    return DataResponse(
        success=True,
        message="Razon social asignada correctamente",
        data=UserRazonSocialResponse.model_validate(assignment),
    )


@router.get("", response_model=PaginatedResponse[UserRazonSocialResponse])
async def list_assignments(
    pagination: PaginationParams = Depends(get_pagination),
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Lista todas las asignaciones. Solo administrador."""
    query = select(UserRazonSocial)
    count_result = await db.execute(select(func.count()).select_from(query.subquery()))
    total = count_result.scalar_one()

    query = query.offset(pagination.offset).limit(pagination.page_size)
    result = await db.execute(query)
    items = result.scalars().all()

    return PaginatedResponse(
        success=True,
        message="Asignaciones obtenidas correctamente",
        data=[UserRazonSocialResponse.model_validate(i) for i in items],
        meta=PaginationMeta.build(total, pagination.page, pagination.page_size),
    )


@router.patch("/{assignment_id}", response_model=DataResponse[UserRazonSocialResponse])
async def update(
    assignment_id: int,
    data: UserRazonSocialUpdate,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Actualiza estado de una asignacion. Solo administrador."""
    result = await db.execute(
        select(UserRazonSocial).where(UserRazonSocial.id == assignment_id)
    )
    assignment = result.scalar_one_or_none()

    if assignment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Asignacion no encontrada"
        )

    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(assignment, field, value)

    return DataResponse(
        success=True,
        message="Asignacion actualizada correctamente",
        data=UserRazonSocialResponse.model_validate(assignment),
    )


@router.delete("/{assignment_id}", response_model=DataResponse[None])
async def revoke(
    assignment_id: int,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Revoca asignacion de razon social. Solo administrador."""
    result = await db.execute(
        select(UserRazonSocial).where(UserRazonSocial.id == assignment_id)
    )
    assignment = result.scalar_one_or_none()

    if assignment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Asignacion no encontrada"
        )

    assignment.is_active = False

    return DataResponse(success=True, message="Asignacion revocada correctamente")
