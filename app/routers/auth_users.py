# app/routers/auth_users.py
from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.schemas.auth import ChangePasswordRequest, LoginRequest, TokenResponse
from app.schemas.common import ResponseBase
from app.services.auth_service import change_password_user, login_user, logout_user

router = APIRouter(prefix="/auth/users", tags=["Auth - Users"])


@router.post("/login", response_model=TokenResponse)
async def login(
    data: LoginRequest, request: Request, db: AsyncSession = Depends(get_db)
):
    """Login para usuarios internos"""
    ip = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")
    return await login_user(data, ip, user_agent, db)


@router.post("/logout", response_model=ResponseBase)
async def logout(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Logout para usuarios internos"""
    ip = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")
    await logout_user(current_user, ip, user_agent, db)
    return ResponseBase(success=True, message="Sesion cerrada correctamente")


@router.post("/change-password", response_model=ResponseBase)
async def change_password(
    data: ChangePasswordRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Cambio de contraseña para usuarios internos.
    Disponible incluso si must_change_password=true
    para permitir el cambio obligatorio en primer login.
    """
    ip = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")
    await change_password_user(data, current_user, ip, user_agent, db)
    return ResponseBase(success=True, message="Contraseña actualizada correctamente")
