# app/routers/user_hierarchy.py
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies.roles import require_admin
from app.models.user import User
from app.models.user_hierarchy import UserHierarchy
from app.schemas.common import DataResponse, PaginatedResponse, PaginationMeta
from app.schemas.user_hierarchy import (
    UserHierarchyCreate,
    UserHierarchyResponse,
    UserHierarchyUpdate,
)
from app.utils.pagination import PaginationParams, get_pagination

router = APIRouter(prefix="/hierarchy", tags=["User Hierarchy"])


@router.post("", response_model=DataResponse[UserHierarchyResponse])
async def create(
    data: UserHierarchyCreate,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Crea relacion jerarquica entre usuarios. Solo administrador."""

    # Validar que no se asigne a si mismo
    if data.parent_user_id == data.child_user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Un usuario no puede ser su propio subordinado",
        )

    # Validar que no exista ya la relacion
    result = await db.execute(
        select(UserHierarchy).where(
            UserHierarchy.parent_user_id == data.parent_user_id,
            UserHierarchy.child_user_id == data.child_user_id,
        )
    )
    existing = result.scalar_one_or_none()

    if existing:
        if existing.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="La relacion jerarquica ya existe",
            )
        # Reactivar si estaba inactiva
        existing.is_active = True
        existing.assigned_by = current_user.id
        return DataResponse(
            success=True,
            message="Relacion jerarquica reactivada correctamente",
            data=UserHierarchyResponse.model_validate(existing),
        )

    hierarchy = UserHierarchy(
        parent_user_id=data.parent_user_id,
        child_user_id=data.child_user_id,
        assigned_by=current_user.id,
    )
    db.add(hierarchy)
    await db.flush()

    return DataResponse(
        success=True,
        message="Relacion jerarquica creada correctamente",
        data=UserHierarchyResponse.model_validate(hierarchy),
    )


@router.get("", response_model=PaginatedResponse[UserHierarchyResponse])
async def list_hierarchy(
    pagination: PaginationParams = Depends(get_pagination),
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Lista todas las relaciones jerarquicas. Solo administrador."""
    from sqlalchemy import func

    query = select(UserHierarchy)
    count_result = await db.execute(select(func.count()).select_from(query.subquery()))
    total = count_result.scalar_one()

    query = query.offset(pagination.offset).limit(pagination.page_size)
    result = await db.execute(query)
    items = result.scalars().all()

    return PaginatedResponse(
        success=True,
        message="Jerarquias obtenidas correctamente",
        data=[UserHierarchyResponse.model_validate(i) for i in items],
        meta=PaginationMeta.build(total, pagination.page, pagination.page_size),
    )


@router.patch("/{hierarchy_id}", response_model=DataResponse[UserHierarchyResponse])
async def update(
    hierarchy_id: int,
    data: UserHierarchyUpdate,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Actualiza estado de una relacion jerarquica. Solo administrador."""
    result = await db.execute(
        select(UserHierarchy).where(UserHierarchy.id == hierarchy_id)
    )
    hierarchy = result.scalar_one_or_none()

    if hierarchy is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Relacion jerarquica no encontrada",
        )

    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(hierarchy, field, value)

    return DataResponse(
        success=True,
        message="Relacion jerarquica actualizada correctamente",
        data=UserHierarchyResponse.model_validate(hierarchy),
    )


@router.delete("/{hierarchy_id}", response_model=DataResponse[None])
async def delete(
    hierarchy_id: int,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Desactiva una relacion jerarquica. Solo administrador."""
    result = await db.execute(
        select(UserHierarchy).where(UserHierarchy.id == hierarchy_id)
    )
    hierarchy = result.scalar_one_or_none()

    if hierarchy is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Relacion jerarquica no encontrada",
        )

    hierarchy.is_active = False

    return DataResponse(
        success=True, message="Relacion jerarquica desactivada correctamente"
    )
