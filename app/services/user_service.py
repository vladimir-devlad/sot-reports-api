# app/services/user_service.py
from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.models.user_email import UserEmail
from app.models.user_phone import UserPhone
from app.schemas.user import UserCreate, UserUnblock, UserUpdate
from app.schemas.user_email import UserEmailCreate, UserEmailUpdate
from app.schemas.user_phone import UserPhoneCreate, UserPhoneUpdate
from app.utils.pagination import PaginationParams
from app.utils.security import get_default_password_users
from app.utils.username import generate_username_user


# =============================================
# HELPERS
# =============================================
async def _get_existing_usernames(db: AsyncSession) -> list[str]:
    """Retorna lista de usernames existentes para validar unicidad"""
    result = await db.execute(select(User.username).where(User.username.isnot(None)))
    return [row[0] for row in result.fetchall()]


async def _get_user_or_404(db: AsyncSession, user_id: int) -> User:
    """Busca usuario por ID o lanza 404"""
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Usuario con id {user_id} no encontrado",
        )
    return user


# =============================================
# CRUD USERS
# =============================================
async def create_user(data: UserCreate, created_by: User, db: AsyncSession) -> User:

    # Generar username unico
    existing_usernames = await _get_existing_usernames(db)
    username = generate_username_user(data.name, data.last_name, existing_usernames)

    # Crear usuario con password por defecto
    user = User(
        name=data.name,
        middle_name=data.middle_name,
        last_name=data.last_name,
        second_last_name=data.second_last_name,
        username=username,
        password=get_default_password_users(),
        role_id=data.role_id,
        is_active=data.is_active,
        must_change_password=True,
    )

    db.add(user)
    await db.flush()  # obtener el id sin hacer commit
    return user


async def get_user(user_id: int, db: AsyncSession) -> User:
    return await _get_user_or_404(db, user_id)


async def get_users(
    pagination: PaginationParams,
    db: AsyncSession,
    is_active: bool | None = None,
    role_id: int | None = None,
    search: str | None = None,
) -> tuple[list[User], int]:

    query = select(User)

    # Filtros opcionales
    if is_active is not None:
        query = query.where(User.is_active == is_active)

    if role_id is not None:
        query = query.where(User.role_id == role_id)

    if search:
        query = query.where(
            (User.name.ilike(f"%{search}%"))
            | (User.last_name.ilike(f"%{search}%"))
            | (User.username.ilike(f"%{search}%"))
        )

    # Total para paginacion
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar_one()

    # Paginacion
    query = query.offset(pagination.offset).limit(pagination.page_size)
    result = await db.execute(query)
    users = result.scalars().all()

    return list(users), total


async def update_user(user_id: int, data: UserUpdate, db: AsyncSession) -> User:
    user = await _get_user_or_404(db, user_id)

    # Actualizar solo campos enviados
    update_data = data.model_dump(exclude_unset=True)

    # Si cambia nombre o apellido regenerar username
    if "name" in update_data or "last_name" in update_data:
        new_name = update_data.get("name", user.name)
        new_last_name = update_data.get("last_name", user.last_name)

        existing_usernames = await _get_existing_usernames(db)
        # Excluir el username actual para no marcar como duplicado
        existing_usernames = [u for u in existing_usernames if u != user.username]

        user.username = generate_username_user(
            new_name, new_last_name, existing_usernames
        )

    for field, value in update_data.items():
        setattr(user, field, value)

    return user


async def delete_user(user_id: int, db: AsyncSession) -> None:
    """Soft delete — solo desactiva el usuario"""
    user = await _get_user_or_404(db, user_id)
    user.is_active = False


async def unblock_user(
    user_id: int, data: UserUnblock, unblocked_by: User, db: AsyncSession
) -> User:
    """Solo el administrador puede desbloquear manualmente"""
    user = await _get_user_or_404(db, user_id)

    if not user.is_blocked:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El usuario no está bloqueado",
        )

    user.is_blocked = False
    user.failed_attempts = 0
    user.blocked_at = None

    return user


async def reset_password_user(user_id: int, reset_by: User, db: AsyncSession) -> User:
    """Resetea contraseña al valor por defecto del .env"""
    user = await _get_user_or_404(db, user_id)

    user.password = get_default_password_users()
    user.must_change_password = True
    user.password_changed_at = None

    return user


# =============================================
# EMAILS
# =============================================
async def add_email(user_id: int, data: UserEmailCreate, db: AsyncSession) -> UserEmail:
    await _get_user_or_404(db, user_id)

    # Verificar que el email no exista
    result = await db.execute(select(UserEmail).where(UserEmail.email == data.email))
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El email ya está registrado en el sistema",
        )

    email = UserEmail(
        user_id=user_id,
        email=data.email,
        is_primary=data.is_primary,
        is_active=data.is_active,
    )

    db.add(email)
    await db.flush()
    return email


async def update_email(
    email_id: int, data: UserEmailUpdate, db: AsyncSession
) -> UserEmail:
    result = await db.execute(select(UserEmail).where(UserEmail.id == email_id))
    email = result.scalar_one_or_none()

    if email is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Email no encontrado"
        )

    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(email, field, value)

    return email


async def delete_email(email_id: int, db: AsyncSession) -> None:
    result = await db.execute(select(UserEmail).where(UserEmail.id == email_id))
    email = result.scalar_one_or_none()

    if email is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Email no encontrado"
        )

    if email.is_primary:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No se puede eliminar el email primario. Asigne otro como primario primero",
        )

    await db.delete(email)


# =============================================
# TELEFONOS
# =============================================
async def add_phone(user_id: int, data: UserPhoneCreate, db: AsyncSession) -> UserPhone:
    await _get_user_or_404(db, user_id)

    phone = UserPhone(
        user_id=user_id,
        phone=data.phone,
        is_primary=data.is_primary,
        is_active=data.is_active,
    )

    db.add(phone)
    await db.flush()
    return phone


async def update_phone(
    phone_id: int, data: UserPhoneUpdate, db: AsyncSession
) -> UserPhone:
    result = await db.execute(select(UserPhone).where(UserPhone.id == phone_id))
    phone = result.scalar_one_or_none()

    if phone is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Telefono no encontrado"
        )

    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(phone, field, value)

    return phone


async def delete_phone(phone_id: int, db: AsyncSession) -> None:
    result = await db.execute(select(UserPhone).where(UserPhone.id == phone_id))
    phone = result.scalar_one_or_none()

    if phone is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Telefono no encontrado"
        )

    if phone.is_primary:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No se puede eliminar el telefono primario. Asigne otro como primario primero",
        )

    await db.delete(phone)
