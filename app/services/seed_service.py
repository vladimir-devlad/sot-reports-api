# app/services/seed_service.py
import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models.role import Role
from app.models.user import User
from app.utils.security import hash_password

logger = logging.getLogger(__name__)

# =============================================
# ROLES FIJOS
# =============================================
ROLES_SEED = [
    {"id": 1, "name": "administrador", "description": "Acceso total al sistema"},
    {
        "id": 2,
        "name": "coordinador",
        "description": "Ve reportes de sus supervisores asignados",
    },
    {
        "id": 3,
        "name": "supervisor",
        "description": "Ve reportes de sus usuarios asignados",
    },
    {
        "id": 4,
        "name": "usuario",
        "description": "Ve reportes de sus razones sociales asignadas",
    },
]


async def seed_roles(db: AsyncSession) -> None:
    """
    Verifica que existan los 4 roles fijos.
    Si no existen los crea. Si existen no hace nada.
    Garantiza que los IDs sean siempre los mismos.
    """
    for role_data in ROLES_SEED:
        result = await db.execute(select(Role).where(Role.id == role_data["id"]))
        role = result.scalar_one_or_none()

        if role is None:
            role = Role(
                id=role_data["id"],
                name=role_data["name"],
                description=role_data["description"],
                is_active=True,
            )
            db.add(role)
            logger.info(f"Rol creado: {role_data['name']} (id={role_data['id']})")
        else:
            # Sincronizar nombre y descripcion por si cambiaron
            role.name = role_data["name"]
            role.description = role_data["description"]

    await db.flush()
    logger.info("Roles sincronizados correctamente")


async def seed_admin(db: AsyncSession) -> None:
    """
    Verifica que exista el usuario administrador.
    Si no existe lo crea con credenciales del .env.
    Si existe actualiza su password y rol por si cambiaron.
    """
    result = await db.execute(
        select(User).where(User.username == settings.ADMIN_USERNAME)
    )
    admin = result.scalar_one_or_none()

    if admin is None:
        admin = User(
            name=settings.ADMIN_NAME,
            last_name=settings.ADMIN_LAST_NAME,
            username=settings.ADMIN_USERNAME,
            password=hash_password(settings.ADMIN_PASSWORD),
            role_id=1,  # siempre rol administrador
            is_active=True,
            must_change_password=False,  # admin no necesita cambiar password
            failed_attempts=0,
            is_blocked=False,
        )
        db.add(admin)
        logger.info(f"Usuario admin creado: {settings.ADMIN_USERNAME}")
    else:
        # Sincronizar por si cambio el password en .env
        admin.password = hash_password(settings.ADMIN_PASSWORD)
        admin.role_id = 1
        admin.is_active = True
        admin.is_blocked = False
        admin.must_change_password = False
        logger.info(f"Usuario admin sincronizado: {settings.ADMIN_USERNAME}")

    await db.flush()
