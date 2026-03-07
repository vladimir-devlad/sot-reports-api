from datetime import datetime, timedelta, timezone
from typing import Optional

import jwt
from passlib.context import CryptContext

from app.config import settings

# =============================================
# HASH DE CONTRASEÑAS
# =============================================
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    """Genera hash bcrypt de la contraseña. Trunca a 72 bytes max."""
    password_bytes = password.encode("utf-8")[:72].decode("utf-8", errors="ignore")
    return pwd_context.hash(password_bytes)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verifica si la contraseña plana coincide con el hash"""
    password_bytes = plain_password.encode("utf-8")[:72].decode(
        "utf-8", errors="ignore"
    )
    return pwd_context.verify(password_bytes, hashed_password)


def get_default_password_users() -> str:
    """Retorna el hash de la contraseña por defecto para users internos"""
    return hash_password(settings.DEFAULT_PASSWORD_USERS)


def get_default_password_razon_social() -> str:
    """Retorna el hash de la contraseña por defecto para razon_social"""
    return hash_password(settings.DEFAULT_PASSWORD_RAZON_SOCIAL)


# =============================================
# JWT USERS INTERNOS
# =============================================
def create_access_token_user(
    user_id: int, role: str, expires_delta: Optional[timedelta] = None
) -> str:
    """Genera access token JWT para users internos"""
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    payload = {"sub": str(user_id), "actor_type": "user", "role": role, "exp": expire}
    return jwt.encode(
        payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM
    )


def create_refresh_token_user(user_id: int) -> str:
    """Genera refresh token JWT para users internos"""
    expire = datetime.now(timezone.utc) + timedelta(
        days=settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS
    )
    payload = {
        "sub": str(user_id),
        "actor_type": "user",
        "type": "refresh",
        "exp": expire,
    }
    return jwt.encode(
        payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM
    )


def decode_token_user(token: str) -> dict:
    """Decodifica y valida token JWT de users internos"""
    return jwt.decode(
        token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM]
    )


# =============================================
# JWT RAZON SOCIAL
# =============================================
def create_access_token_razon_social(
    razon_social_id: int, name_razon_social: str
) -> str:
    expire = datetime.now(timezone.utc) + timedelta(
        minutes=settings.JWT_RS_ACCESS_TOKEN_EXPIRE_MINUTES
    )
    payload = {
        "sub": str(razon_social_id),
        "actor_type": "razon_social",
        "name_razon_social": name_razon_social,
        "exp": expire,
    }
    return jwt.encode(
        payload, settings.JWT_RS_SECRET_KEY, algorithm=settings.JWT_RS_ALGORITHM
    )


def create_refresh_token_razon_social(
    razon_social_id: int, name_razon_social: str
) -> str:
    expire = datetime.now(timezone.utc) + timedelta(
        days=settings.JWT_RS_REFRESH_TOKEN_EXPIRE_DAYS
    )
    payload = {
        "sub": str(razon_social_id),
        "actor_type": "razon_social",
        "name_razon_social": name_razon_social,
        "type": "refresh",
        "exp": expire,
    }
    return jwt.encode(
        payload, settings.JWT_RS_SECRET_KEY, algorithm=settings.JWT_RS_ALGORITHM
    )


def decode_token_razon_social(token: str) -> dict:
    """Decodifica y valida token JWT de razon_social"""
    return jwt.decode(
        token, settings.JWT_RS_SECRET_KEY, algorithms=[settings.JWT_RS_ALGORITHM]
    )
