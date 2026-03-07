# app/routers/user_phones.py
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies.roles import require_admin
from app.models.user import User
from app.schemas.common import DataResponse
from app.schemas.user_phone import UserPhoneCreate, UserPhoneResponse, UserPhoneUpdate
from app.services.user_service import add_phone, delete_phone, update_phone

router = APIRouter(prefix="/users/{user_id}/phones", tags=["User Phones"])


@router.post("", response_model=DataResponse[UserPhoneResponse])
async def add(
    user_id: int,
    data: UserPhoneCreate,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Agrega telefono a un usuario. Solo administrador."""
    phone = await add_phone(user_id, data, db)
    return DataResponse(
        success=True,
        message="Telefono agregado correctamente",
        data=UserPhoneResponse.model_validate(phone),
    )


@router.patch("/{phone_id}", response_model=DataResponse[UserPhoneResponse])
async def update(
    user_id: int,
    phone_id: int,
    data: UserPhoneUpdate,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Actualiza telefono de un usuario. Solo administrador."""
    phone = await update_phone(phone_id, data, db)
    return DataResponse(
        success=True,
        message="Telefono actualizado correctamente",
        data=UserPhoneResponse.model_validate(phone),
    )


@router.delete("/{phone_id}", response_model=DataResponse[None])
async def delete(
    user_id: int,
    phone_id: int,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Elimina telefono de un usuario. Solo administrador."""
    await delete_phone(phone_id, db)
    return DataResponse(success=True, message="Telefono eliminado correctamente")
