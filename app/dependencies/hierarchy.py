from fastapi import Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies.auth import verify_password_changed
from app.models.user import User


async def get_visible_razon_social_ids(
    current_user: User = Depends(verify_password_changed),
    db: AsyncSession = Depends(get_db),
) -> list[int]:
    """
    Retorna los IDs de razon_social que puede ver el usuario
    segun su rol y jerarquia.

    - administrador → ve todas
    - coordinador   → ve las de sus supervisores y sus usuarios
    - supervisor    → ve las de sus usuarios
    - usuario       → ve solo las asignadas directamente
    """
    role = current_user.role.name

    # Administrador ve todo
    if role == "administrador":
        result = await db.execute(
            text("SELECT id FROM razon_social WHERE is_active = true")
        )
        return [row[0] for row in result.fetchall()]

    # Para los demas roles usar consulta recursiva
    query = text("""
        WITH RECURSIVE cadena AS (
            -- Punto de partida: el usuario actual
            SELECT :user_id AS user_id

            UNION ALL

            -- Bajar en la jerarquia
            SELECT h.child_user_id
            FROM user_hierarchy h
            INNER JOIN cadena c ON h.parent_user_id = c.user_id
            WHERE h.is_active = true
        )
        SELECT DISTINCT urs.razon_social_id
        FROM user_razon_social urs
        INNER JOIN cadena c ON urs.user_id = c.user_id
        WHERE urs.is_active = true
    """)

    result = await db.execute(query, {"user_id": current_user.id})
    return [row[0] for row in result.fetchall()]
