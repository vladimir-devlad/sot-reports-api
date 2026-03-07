from datetime import datetime
from typing import Optional

from pydantic import BaseModel

from app.schemas.user import UserSummary


# =============================================
# REQUEST
# =============================================
class UserHierarchyCreate(BaseModel):
    parent_user_id: int
    child_user_id: int


class UserHierarchyUpdate(BaseModel):
    is_active: Optional[bool] = None


# =============================================
# RESPONSE
# =============================================
class UserHierarchyResponse(BaseModel):
    id: int
    parent_user_id: int
    child_user_id: int
    assigned_by: int
    assigned_at: datetime
    is_active: bool
    parent: Optional[UserSummary] = None
    child: Optional[UserSummary] = None

    class Config:
        from_attributes = True
