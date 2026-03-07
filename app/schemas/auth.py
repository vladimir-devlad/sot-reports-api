# app/schemas/auth.py
from typing import Optional

from pydantic import BaseModel


# =============================================
# REQUEST
# =============================================
class LoginRequest(BaseModel):
    username: str
    password: str


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str
    confirm_password: str


# =============================================
# RESPONSE
# =============================================
class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    must_change_password: bool = False
    name_razon_social: Optional[str] = None


class RefreshTokenRequest(BaseModel):
    refresh_token: str


class TokenPayload(BaseModel):
    sub: int  # id del actor
    actor_type: str  # "user" o "razon_social"
    role: Optional[str] = None  # solo para users internos
    exp: int
