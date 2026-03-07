import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.razon_social import RazonSocial
from app.models.user import User
from app.utils.security import decode_token_razon_social, decode_token_user

bearer_scheme = HTTPBearer()


# =============================================
# OBTENER USUARIO INTERNO AUTENTICADO
# =============================================
async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="No se pudo validar las credenciales",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = decode_token_user(credentials.credentials)
        user_id: int = int(payload.get("sub"))
        actor_type: str = payload.get("actor_type")

        if actor_type != "user":
            raise credentials_exception

    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token expirado",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except jwt.InvalidTokenError:
        raise credentials_exception

    # Buscar usuario en BD
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if user is None:
        raise credentials_exception

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Usuario inactivo"
        )

    if user.is_blocked:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Usuario bloqueado. Intente en 10 minutos o contacte al administrador",
        )

    return user


# =============================================
# OBTENER RAZON SOCIAL AUTENTICADA
# =============================================
async def get_current_razon_social(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> RazonSocial:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="No se pudo validar las credenciales",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = decode_token_razon_social(credentials.credentials)
        rs_id: int = int(payload.get("sub"))
        actor_type: str = payload.get("actor_type")

        if actor_type != "razon_social":
            raise credentials_exception

    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token expirado",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except jwt.InvalidTokenError:
        raise credentials_exception

    # Buscar razon social en BD
    result = await db.execute(select(RazonSocial).where(RazonSocial.id == rs_id))
    razon_social = result.scalar_one_or_none()

    if razon_social is None:
        raise credentials_exception

    if not razon_social.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Razon social inactiva"
        )

    if razon_social.is_blocked:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cuenta bloqueada. Intente en 10 minutos o contacte al administrador",
        )

    return razon_social


# =============================================
# VERIFICAR CAMBIO DE CONTRASEÑA PENDIENTE
# =============================================
async def verify_password_changed(
    current_user: User = Depends(get_current_user),
) -> User:
    """Bloquea acceso si el usuario no ha cambiado su contraseña temporal"""
    if current_user.must_change_password:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Debe cambiar su contraseña antes de continuar",
        )
    return current_user


async def verify_password_changed_rs(
    current_rs: RazonSocial = Depends(get_current_razon_social),
) -> RazonSocial:
    """Bloquea acceso si la razon social no ha cambiado su contraseña temporal"""
    if current_rs.must_change_password:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Debe cambiar su contraseña antes de continuar",
        )
    return current_rs
