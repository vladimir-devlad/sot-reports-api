# app/services/auth_service.py
# from datetime import datetime, timedelta
from datetime import datetime, timedelta

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.razon_social import RazonSocial
from app.models.session_log import SessionLog
from app.models.user import User
from app.schemas.auth import ChangePasswordRequest, LoginRequest, TokenResponse
from app.utils.security import (
    create_access_token_razon_social,
    create_access_token_user,
    create_refresh_token_razon_social,
    create_refresh_token_user,
    hash_password,
    verify_password,
)

# =============================================
# CONSTANTES
# =============================================
MAX_FAILED_ATTEMPTS = 5
BLOCK_DURATION_MINUTES = 10


# =============================================
# HELPERS
# =============================================
async def _register_session_event(
    db: AsyncSession,
    actor_type: str,
    actor_id: int,
    evento: str,
    ip_address: str | None,
    user_agent: str | None,
    intentos_fallidos: int = 0,
) -> None:
    log = SessionLog(
        actor_type=actor_type,
        actor_id=actor_id,
        evento=evento,
        ip_address=ip_address,
        user_agent=user_agent,
        intentos_fallidos=intentos_fallidos,
    )
    db.add(log)
    await db.flush()


def _check_auto_unblock(actor: User | RazonSocial) -> bool:
    if not actor.is_blocked or actor.blocked_at is None:
        return False

    now = datetime.utcnow()
    elapsed = now - actor.blocked_at  # ambos naive

    if elapsed >= timedelta(minutes=BLOCK_DURATION_MINUTES):
        actor.is_blocked = False
        actor.failed_attempts = 0
        actor.blocked_at = None
        return True

    return False


def _remaining_minutes(blocked_at: datetime) -> int:
    elapsed_seconds = (datetime.utcnow() - blocked_at).seconds
    return max(0, BLOCK_DURATION_MINUTES - int(elapsed_seconds / 60))


# =============================================
# AUTH USERS INTERNOS
# =============================================
async def login_user(
    data: LoginRequest, ip_address: str | None, user_agent: str | None, db: AsyncSession
) -> TokenResponse:

    result = await db.execute(select(User).where(User.username == data.username))
    user = result.scalar_one_or_none()

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Credenciales incorrectas"
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Usuario inactivo"
        )

    # Verificar desbloqueo automatico
    was_unblocked = _check_auto_unblock(user)
    if was_unblocked:
        await _register_session_event(
            db, "user", user.id, "auto_unblocked", ip_address, user_agent
        )

    # Verificar bloqueo
    if user.is_blocked:
        await _register_session_event(
            db,
            "user",
            user.id,
            "login_fail_blocked",
            ip_address,
            user_agent,
            user.failed_attempts,
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Usuario bloqueado. Intente en {_remaining_minutes(user.blocked_at)} minutos",
        )

    # Verificar contraseña
    if not verify_password(data.password, user.password):
        user.failed_attempts += 1

        if user.failed_attempts >= MAX_FAILED_ATTEMPTS:
            user.is_blocked = True
            user.blocked_at = datetime.utcnow()
            await _register_session_event(
                db,
                "user",
                user.id,
                "account_blocked",
                ip_address,
                user_agent,
                user.failed_attempts,
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Usuario bloqueado por superar el limite de intentos fallidos",
            )

        await _register_session_event(
            db,
            "user",
            user.id,
            "login_fail",
            ip_address,
            user_agent,
            user.failed_attempts,
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Credenciales incorrectas. "
            f"Intentos restantes: {MAX_FAILED_ATTEMPTS - user.failed_attempts}",
        )

    # Login exitoso
    user.failed_attempts = 0
    user.last_login = datetime.utcnow()

    await _register_session_event(
        db, "user", user.id, "login_ok", ip_address, user_agent
    )

    access_token = create_access_token_user(user.id, user.role.name)
    refresh_token = create_refresh_token_user(user.id)

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        must_change_password=user.must_change_password,
    )


async def change_password_user(
    data: ChangePasswordRequest,
    current_user: User,
    ip_address: str | None,
    user_agent: str | None,
    db: AsyncSession,
) -> None:

    if data.new_password != data.confirm_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La nueva contraseña y la confirmacion no coinciden",
        )

    if not verify_password(data.current_password, current_user.password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La contraseña actual es incorrecta",
        )

    if verify_password(data.new_password, current_user.password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La nueva contraseña no puede ser igual a la actual",
        )

    current_user.password = hash_password(data.new_password)
    current_user.must_change_password = False
    current_user.password_changed_at = datetime.utcnow()

    await _register_session_event(
        db, "user", current_user.id, "password_changed", ip_address, user_agent
    )


async def logout_user(
    current_user: User, ip_address: str | None, user_agent: str | None, db: AsyncSession
) -> None:
    await _register_session_event(
        db, "user", current_user.id, "logout", ip_address, user_agent
    )


# =============================================
# AUTH RAZON SOCIAL
# =============================================
async def login_razon_social(
    data: LoginRequest, ip: str | None, user_agent: str | None, db: AsyncSession
) -> TokenResponse:

    result = await db.execute(
        select(RazonSocial).where(RazonSocial.username_razon_social == data.username)
    )
    rs = result.scalar_one_or_none()

    if rs is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Credenciales incorrectas"
        )

    # Auto-desbloqueo si pasaron 10 minutos
    was_unblocked = _check_auto_unblock(rs)
    if was_unblocked:
        await _register_session_event(
            db, "razon_social", rs.id, "auto_unblocked", ip, user_agent
        )

    if rs.is_blocked:
        await _register_session_event(
            db,
            "razon_social",
            rs.id,
            "login_fail_blocked",
            ip,
            user_agent,
            rs.failed_attempts,
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Cuenta bloqueada. Intente en {_remaining_minutes(rs.blocked_at)} minutos",
        )

    if not rs.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Cuenta inactiva"
        )

    if not verify_password(data.password, rs.password):
        rs.failed_attempts += 1

        if rs.failed_attempts >= MAX_FAILED_ATTEMPTS:
            rs.is_blocked = True
            rs.blocked_at = datetime.utcnow()
            await _register_session_event(
                db,
                "razon_social",
                rs.id,
                "account_blocked",
                ip,
                user_agent,
                rs.failed_attempts,
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cuenta bloqueada por superar el limite de intentos fallidos",
            )

        await _register_session_event(
            db, "razon_social", rs.id, "login_fail", ip, user_agent, rs.failed_attempts
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Credenciales incorrectas. "
            f"Intentos restantes: {MAX_FAILED_ATTEMPTS - rs.failed_attempts}",
        )

    # Login exitoso
    rs.failed_attempts = 0
    rs.last_login = datetime.utcnow()

    await _register_session_event(db, "razon_social", rs.id, "login_ok", ip, user_agent)

    return TokenResponse(
        access_token=create_access_token_razon_social(rs.id, rs.name_razon_social),
        refresh_token=create_refresh_token_razon_social(rs.id, rs.name_razon_social),
        token_type="bearer",
        must_change_password=rs.must_change_password,
        name_razon_social=rs.name_razon_social,
    )


async def change_password_razon_social(
    data: ChangePasswordRequest,
    current_rs: RazonSocial,
    ip_address: str | None,
    user_agent: str | None,
    db: AsyncSession,
) -> None:

    if data.new_password != data.confirm_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La nueva contraseña y la confirmacion no coinciden",
        )

    if not verify_password(data.current_password, current_rs.password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La contraseña actual es incorrecta",
        )

    if verify_password(data.new_password, current_rs.password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La nueva contraseña no puede ser igual a la actual",
        )

    current_rs.password = hash_password(data.new_password)
    current_rs.must_change_password = False
    current_rs.password_changed_at = datetime.utcnow()

    await _register_session_event(
        db, "razon_social", current_rs.id, "password_changed", ip_address, user_agent
    )


async def logout_razon_social(
    current_rs: RazonSocial,
    ip_address: str | None,
    user_agent: str | None,
    db: AsyncSession,
) -> None:
    await _register_session_event(
        db, "razon_social", current_rs.id, "logout", ip_address, user_agent
    )
