from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr


# =============================================
# BASE
# =============================================
class UserEmailBase(BaseModel):
    email: EmailStr
    is_primary: bool = False
    is_active: bool = True


# =============================================
# REQUEST
# =============================================
class UserEmailCreate(UserEmailBase):
    pass


class UserEmailUpdate(BaseModel):
    is_primary: Optional[bool] = None
    is_active: Optional[bool] = None


# =============================================
# RESPONSE
# =============================================
class UserEmailResponse(UserEmailBase):
    id: int
    user_id: int
    created_at: datetime

    class Config:
        from_attributes = True
