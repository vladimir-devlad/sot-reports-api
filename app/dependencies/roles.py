from fastapi import Depends, HTTPException, status

from app.dependencies.auth import verify_password_changed
from app.models.user import User


# =============================================
# ROLES PERMITIDOS
# =============================================
def require_roles(*roles: str):
    """
    Dependency factory para validar roles.
    Uso: Depends(require_roles("administrador", "coordinador"))
    """

    async def role_checker(
        current_user: User = Depends(verify_password_changed),
    ) -> User:
        if current_user.role.name not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Acceso denegado. Roles permitidos: {', '.join(roles)}",
            )
        return current_user

    return role_checker


# =============================================
# SHORTCUTS DE ROLES COMUNES
# =============================================
def require_admin(current_user: User = Depends(require_roles("administrador"))) -> User:
    """Solo administrador"""
    return current_user


def require_admin_or_coordinador(
    current_user: User = Depends(require_roles("administrador", "coordinador")),
) -> User:
    """Administrador o coordinador"""
    return current_user


def require_admin_coordinador_supervisor(
    current_user: User = Depends(
        require_roles("administrador", "coordinador", "supervisor")
    ),
) -> User:
    """Administrador, coordinador o supervisor"""
    return current_user


def require_any_internal_user(
    current_user: User = Depends(
        require_roles("administrador", "coordinador", "supervisor", "usuario")
    ),
) -> User:
    """Cualquier usuario interno autenticado"""
    return current_user
