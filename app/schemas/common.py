from math import ceil
from typing import Generic, Optional, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class ResponseBase(BaseModel):
    """Respuesta generica para todos los endpoints"""

    success: bool
    message: str


class DataResponse(ResponseBase, Generic[T]):
    """Respuesta con data"""

    data: Optional[T] = None


class PaginationMeta(BaseModel):
    """Metadatos de paginacion"""

    total: int
    page: int
    page_size: int
    total_pages: int

    @classmethod
    def build(cls, total: int, page: int, page_size: int) -> "PaginationMeta":
        return cls(
            total=total,
            page=page,
            page_size=page_size,
            total_pages=ceil(total / page_size) if page_size > 0 else 0,
        )


class PaginatedResponse(ResponseBase, Generic[T]):
    """Respuesta paginada generica"""

    data: list[T] = []
    meta: PaginationMeta
