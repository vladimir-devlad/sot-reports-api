# app/routers/user_emails.py
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies.roles import require_admin
from app.models.user import User
from app.schemas.common import DataResponse
from app.schemas.user_email import UserEmailCreate, UserEmailResponse, UserEmailUpdate
from app.services.user_service import add_email, delete_email, update_email

router = APIRouter(prefix="/users/{user_id}/emails", tags=["User Emails"])


@router.post("", response_model=DataResponse[UserEmailResponse])
async def add(
    user_id: int,
    data: UserEmailCreate,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Agrega email a un usuario. Solo administrador."""
    email = await add_email(user_id, data, db)
    return DataResponse(
        success=True,
        message="Email agregado correctamente",
        data=UserEmailResponse.model_validate(email),
    )


@router.patch("/{email_id}", response_model=DataResponse[UserEmailResponse])
async def update(
    user_id: int,
    email_id: int,
    data: UserEmailUpdate,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Actualiza email de un usuario. Solo administrador."""
    email = await update_email(email_id, data, db)
    return DataResponse(
        success=True,
        message="Email actualizado correctamente",
        data=UserEmailResponse.model_validate(email),
    )


@router.delete("/{email_id}", response_model=DataResponse[None])
async def delete(
    user_id: int,
    email_id: int,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Elimina email de un usuario. Solo administrador."""
    await delete_email(email_id, db)
    return DataResponse(success=True, message="Email eliminado correctamente")
