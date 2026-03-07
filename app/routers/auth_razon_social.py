# app/routers/auth_razon_social.py
from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies.auth import get_current_razon_social
from app.models.razon_social import RazonSocial
from app.schemas.auth import ChangePasswordRequest, LoginRequest, TokenResponse
from app.schemas.common import ResponseBase
from app.services.auth_service import (
    change_password_razon_social,
    login_razon_social,
    logout_razon_social,
)

router = APIRouter(prefix="/auth/razon-social", tags=["Auth - Razon Social"])


@router.post("/login", response_model=TokenResponse)
async def login(
    data: LoginRequest, request: Request, db: AsyncSession = Depends(get_db)
):
    """Login para razones sociales"""
    ip = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")
    return await login_razon_social(data, ip, user_agent, db)


@router.post("/logout", response_model=ResponseBase)
async def logout(
    request: Request,
    current_rs: RazonSocial = Depends(get_current_razon_social),
    db: AsyncSession = Depends(get_db),
):
    """Logout para razones sociales"""
    ip = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")
    await logout_razon_social(current_rs, ip, user_agent, db)
    return ResponseBase(success=True, message="Sesion cerrada correctamente")


@router.post("/change-password", response_model=ResponseBase)
async def change_password(
    data: ChangePasswordRequest,
    request: Request,
    current_rs: RazonSocial = Depends(get_current_razon_social),
    db: AsyncSession = Depends(get_db),
):
    """
    Cambio de contraseña para razones sociales.
    Disponible incluso si must_change_password=true
    para permitir el cambio obligatorio en primer login.
    """
    ip = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")
    await change_password_razon_social(data, current_rs, ip, user_agent, db)
    return ResponseBase(success=True, message="Contraseña actualizada correctamente")
