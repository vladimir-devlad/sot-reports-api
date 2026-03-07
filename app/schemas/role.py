from datetime import datetime
from typing import Optional

from pydantic import BaseModel


# =============================================
# BASE
# =============================================
class RoleBase(BaseModel):
    name: str
    description: Optional[str] = None
    is_active: bool = True


# =============================================
# REQUEST
# =============================================
class RoleCreate(RoleBase):
    pass


class RoleUpdate(BaseModel):
    description: Optional[str] = None
    is_active: Optional[bool] = None


# =============================================
# RESPONSE
# =============================================
class RoleResponse(RoleBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True
