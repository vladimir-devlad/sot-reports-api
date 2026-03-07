from datetime import datetime
from typing import Optional

from pydantic import BaseModel


# =============================================
# BASE
# =============================================
class RazonSocialBase(BaseModel):
    name_razon_social: str
    is_active: bool = True


# =============================================
# REQUEST
# =============================================
class RazonSocialUpdate(BaseModel):
    """Solo el admin puede modificar razon_social"""

    is_active: Optional[bool] = None


class RazonSocialUnblock(BaseModel):
    reason: str


class RazonSocialResetPassword(BaseModel):
    reason: str


# =============================================
# RESPONSE
# =============================================
class RazonSocialResponse(RazonSocialBase):
    id: int
    username_razon_social: Optional[str]
    must_change_password: bool
    is_blocked: bool
    blocked_at: Optional[datetime]
    last_login: Optional[datetime]
    password_changed_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class RazonSocialSummary(BaseModel):
    """Vista reducida para listas"""

    id: int
    name_razon_social: str
    username_razon_social: Optional[str]
    is_active: bool
    is_blocked: bool

    class Config:
        from_attributes = True
