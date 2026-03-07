# app/routers/roles.py
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies.roles import require_admin
from app.models.role import Role
from app.models.user import User
from app.schemas.common import DataResponse, PaginatedResponse, PaginationMeta
from app.schemas.role import RoleResponse, RoleUpdate
from app.utils.pagination import PaginationParams, get_pagination

router = APIRouter(prefix="/roles", tags=["Roles"])


@router.get("", response_model=PaginatedResponse[RoleResponse])
async def get_roles(
    pagination: PaginationParams = Depends(get_pagination),
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Lista todos los roles. Solo administrador."""
    result = await db.execute(select(Role).order_by(Role.id))
    roles = result.scalars().all()
    total = len(roles)

    return PaginatedResponse(
        success=True,
        message="Roles obtenidos correctamente",
        data=[RoleResponse.model_validate(r) for r in roles],
        meta=PaginationMeta.build(total, pagination.page, pagination.page_size),
    )


@router.get("/{role_id}", response_model=DataResponse[RoleResponse])
async def get_role(
    role_id: int,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Obtiene un rol por ID. Solo administrador."""
    from fastapi import HTTPException, status

    result = await db.execute(select(Role).where(Role.id == role_id))
    role = result.scalar_one_or_none()

    if role is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Rol no encontrado"
        )

    return DataResponse(
        success=True,
        message="Rol obtenido correctamente",
        data=RoleResponse.model_validate(role),
    )


@router.patch("/{role_id}", response_model=DataResponse[RoleResponse])
async def update_role(
    role_id: int,
    data: RoleUpdate,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Actualiza descripcion o estado de un rol. Solo administrador."""
    from fastapi import HTTPException, status

    result = await db.execute(select(Role).where(Role.id == role_id))
    role = result.scalar_one_or_none()

    if role is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Rol no encontrado"
        )

    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(role, field, value)

    return DataResponse(
        success=True,
        message="Rol actualizado correctamente",
        data=RoleResponse.model_validate(role),
    )
