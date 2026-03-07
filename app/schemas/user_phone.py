from datetime import datetime
from typing import Optional

from pydantic import BaseModel


# =============================================
# BASE
# =============================================
class UserPhoneBase(BaseModel):
    phone: str
    is_primary: bool = False
    is_active: bool = True


# =============================================
# REQUEST
# =============================================
class UserPhoneCreate(UserPhoneBase):
    pass


class UserPhoneUpdate(BaseModel):
    is_primary: Optional[bool] = None
    is_active: Optional[bool] = None


# =============================================
# RESPONSE
# =============================================
class UserPhoneResponse(UserPhoneBase):
    id: int
    user_id: int
    created_at: datetime

    class Config:
        from_attributes = True
