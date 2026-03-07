from datetime import datetime
from typing import Optional

from pydantic import BaseModel

from app.schemas.role import RoleResponse
from app.schemas.user_email import UserEmailResponse
from app.schemas.user_phone import UserPhoneResponse


# =============================================
# BASE
# =============================================
class UserBase(BaseModel):
    name: str
    middle_name: Optional[str] = None
    last_name: str
    second_last_name: Optional[str] = None
    role_id: int
    is_active: bool = True


# =============================================
# REQUEST
# =============================================
class UserCreate(UserBase):
    """El username y password los genera el API automaticamente"""

    pass


class UserUpdate(BaseModel):
    name: Optional[str] = None
    middle_name: Optional[str] = None
    last_name: Optional[str] = None
    second_last_name: Optional[str] = None
    role_id: Optional[int] = None
    is_active: Optional[bool] = None


class UserUnblock(BaseModel):
    """Solo el administrador puede desbloquear manualmente"""

    reason: str


# =============================================
# RESPONSE
# =============================================
class UserResponse(UserBase):
    id: int
    username: Optional[str]
    must_change_password: bool
    is_blocked: bool
    blocked_at: Optional[datetime]
    last_login: Optional[datetime]
    password_changed_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime
    role: Optional[RoleResponse] = None
    emails: list[UserEmailResponse] = []
    phones: list[UserPhoneResponse] = []

    class Config:
        from_attributes = True


class UserSummary(BaseModel):
    """Vista reducida para listas y jerarquias"""

    id: int
    name: str
    last_name: str
    username: Optional[str]
    is_active: bool
    is_blocked: bool
    role: Optional[RoleResponse] = None

    class Config:
        from_attributes = True
