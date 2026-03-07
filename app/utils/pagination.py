from dataclasses import dataclass

from fastapi import Query


@dataclass
class PaginationParams:
    """Parametros de paginacion reutilizables en cualquier endpoint"""

    page: int
    page_size: int

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size


def get_pagination(
    page: int = Query(default=1, ge=1, description="Numero de pagina"),
    page_size: int = Query(
        default=20, ge=1, le=100, description="Registros por pagina"
    ),
) -> PaginationParams:
    """Dependency de paginacion para usar en routers"""
    return PaginationParams(page=page, page_size=page_size)
