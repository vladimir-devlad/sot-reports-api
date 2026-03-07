from datetime import datetime
from typing import Optional

from pydantic import BaseModel

from app.schemas.razon_social import RazonSocialSummary
from app.schemas.user import UserSummary


# =============================================
# REQUEST
# =============================================
class UserRazonSocialCreate(BaseModel):
    user_id: int
    razon_social_id: int


class UserRazonSocialUpdate(BaseModel):
    is_active: Optional[bool] = None


# =============================================
# RESPONSE
# =============================================
class UserRazonSocialResponse(BaseModel):
    id: int
    user_id: int
    razon_social_id: int
    assigned_by: int
    assigned_at: datetime
    is_active: bool
    user: Optional[UserSummary] = None
    razon_social: Optional[RazonSocialSummary] = None

    class Config:
        from_attributes = True
