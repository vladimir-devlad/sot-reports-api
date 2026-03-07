# app/services/carga_masiva_service.py
import io

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.razon_social import RazonSocial
from app.models.role import Role
from app.models.user import User
from app.models.user_email import UserEmail
from app.models.user_hierarchy import UserHierarchy
from app.models.user_phone import UserPhone
from app.models.user_razon_social import UserRazonSocial
from app.schemas.carga_masiva import CargaMasivaResponse, FilaResultado
from app.utils.security import get_default_password_users
from app.utils.username import generate_username_user


# =============================================
# HELPERS
# =============================================
def safe_str(value) -> str:
    if value is None:
        return ""
    return str(value).strip()


async def _get_role_id(role_name: str, db: AsyncSession) -> int:
    result = await db.execute(select(Role).where(Role.name == role_name))
    role = result.scalar_one_or_none()
    if role is None:
        raise ValueError(f"Rol '{role_name}' no encontrado en BD")
    return role.id


async def _get_existing_usernames(db: AsyncSession) -> list[str]:
    result = await db.execute(select(User.username).where(User.username.isnot(None)))
    return [row[0] for row in result.fetchall()]


async def _get_user_by_username(username: str, db: AsyncSession) -> User | None:
    result = await db.execute(select(User).where(User.username == username))
    return result.scalar_one_or_none()


async def _get_razon_social_by_name(name: str, db: AsyncSession) -> RazonSocial | None:
    result = await db.execute(
        select(RazonSocial).where(RazonSocial.name_razon_social == name.upper().strip())
    )
    return result.scalar_one_or_none()


def _parse_excel(content: bytes) -> dict:
    """Lee el Excel y retorna un dict con cada hoja como lista de dicts"""
    import openpyxl

    wb = openpyxl.load_workbook(io.BytesIO(content), data_only=True)
    sheets = {}
    for sheet_name in wb.sheetnames:
        ws = wb[sheet_name]
        rows = list(ws.iter_rows(values_only=True))
        if not rows:
            continue
        headers = [safe_str(h) for h in rows[0]]
        data = []
        for row in rows[1:]:
            row_dict = {headers[i]: safe_str(v) for i, v in enumerate(row)}
            # Ignorar filas completamente vacias
            if any(v for v in row_dict.values()):
                data.append(row_dict)
        sheets[sheet_name.lower()] = data
    return sheets


async def _add_emails(user_id: int, row: dict, db: AsyncSession) -> None:
    """Agrega emails al usuario validando unicidad"""
    for email_col in ["Email1", "Email2"]:
        email = safe_str(row.get(email_col, ""))
        if not email:
            continue
        result = await db.execute(select(UserEmail).where(UserEmail.email == email))
        if result.scalar_one_or_none():
            raise ValueError(f"Email '{email}' ya registrado en el sistema")
        is_primary = email_col == "Email1"
        db.add(UserEmail(user_id=user_id, email=email, is_primary=is_primary))


async def _add_phones(user_id: int, row: dict, db: AsyncSession) -> None:
    """Agrega telefonos al usuario"""
    for phone_col in ["Phone1", "Phone2"]:
        phone = safe_str(row.get(phone_col, ""))
        if not phone:
            continue
        is_primary = phone_col == "Phone1"
        db.add(UserPhone(user_id=user_id, phone=phone, is_primary=is_primary))


def _create_user_obj(
    name: str,
    middle_name: str | None,
    last_name: str,
    second_last_name: str | None,
    username: str,
    role_id: int,
) -> User:
    """Crea objeto User con valores por defecto"""
    return User(
        name=name,
        middle_name=middle_name,
        last_name=last_name,
        second_last_name=second_last_name,
        username=username,
        password=get_default_password_users(),
        role_id=role_id,
        is_active=True,
        must_change_password=True,
    )


# =============================================
# PROCESAR COORDINADORES
# =============================================
async def _process_coordinadores(
    rows: list[dict], admin_id: int, db: AsyncSession
) -> list[FilaResultado]:
    resultados = []
    role_id = await _get_role_id("coordinador", db)

    for i, row in enumerate(rows, start=2):
        fila = i
        try:
            name = safe_str(row.get("Name", "")).title()
            last_name = safe_str(row.get("LastName", "")).title()

            if not name:
                raise ValueError("Name es obligatorio")
            if not last_name:
                raise ValueError("LastName es obligatorio")

            middle_name = safe_str(row.get("MiddleName", "")).title() or None
            second_last_name = safe_str(row.get("SecondLastName", "")).title() or None

            # Generar username unico
            existing_usernames = await _get_existing_usernames(db)
            username = generate_username_user(name, last_name, existing_usernames)

            # Crear usuario
            user = _create_user_obj(
                name, middle_name, last_name, second_last_name, username, role_id
            )
            db.add(user)
            await db.flush()

            # Emails y telefonos
            await _add_emails(user.id, row, db)
            await _add_phones(user.id, row, db)
            await db.flush()

            resultados.append(
                FilaResultado(
                    hoja="coordinadores",
                    fila=fila,
                    estado="ok",
                    mensaje="Coordinador creado correctamente",
                    username=username,
                )
            )

        except ValueError as e:
            await db.rollback()
            resultados.append(
                FilaResultado(
                    hoja="coordinadores", fila=fila, estado="error", mensaje=str(e)
                )
            )
        except Exception as e:
            await db.rollback()
            resultados.append(
                FilaResultado(
                    hoja="coordinadores",
                    fila=fila,
                    estado="error",
                    mensaje=f"Error inesperado: {str(e)}",
                )
            )

    return resultados


# =============================================
# PROCESAR SUPERVISORES
# =============================================
async def _process_supervisores(
    rows: list[dict], admin_id: int, db: AsyncSession
) -> list[FilaResultado]:
    resultados = []
    role_id = await _get_role_id("supervisor", db)

    for i, row in enumerate(rows, start=2):
        fila = i
        try:
            name = safe_str(row.get("Name", "")).title()
            last_name = safe_str(row.get("LastName", "")).title()

            if not name:
                raise ValueError("Name es obligatorio")
            if not last_name:
                raise ValueError("LastName es obligatorio")

            middle_name = safe_str(row.get("MiddleName", "")).title() or None
            second_last_name = safe_str(row.get("SecondLastName", "")).title() or None

            # =============================================
            # Validar coordinadores
            # Coordinador1 obligatorio, Coordinador2 opcional
            # Un supervisor puede pertenecer a multiples coordinadores
            # Herencia: coordinador ve todo lo que ve el supervisor
            # =============================================
            coordinadores = []
            for coord_col in ["Coordinador1", "Coordinador2"]:
                coord_username = safe_str(row.get(coord_col, ""))
                if not coord_username:
                    if coord_col == "Coordinador1":
                        raise ValueError("Coordinador1 es obligatorio")
                    continue

                coordinador = await _get_user_by_username(coord_username, db)
                if coordinador is None:
                    raise ValueError(f"Coordinador '{coord_username}' no encontrado")
                if coordinador.role.name != "coordinador":
                    raise ValueError(f"'{coord_username}' no tiene rol de coordinador")
                if coordinador.id not in [c.id for c in coordinadores]:
                    coordinadores.append(coordinador)

            if not coordinadores:
                raise ValueError("Debe tener al menos un coordinador asignado")

            # Generar username unico
            existing_usernames = await _get_existing_usernames(db)
            username = generate_username_user(name, last_name, existing_usernames)

            # Crear usuario
            user = _create_user_obj(
                name, middle_name, last_name, second_last_name, username, role_id
            )
            db.add(user)
            await db.flush()

            # =============================================
            # Jerarquia coordinador(es) -> supervisor
            # El coordinador hereda automaticamente las razon_social
            # que el supervisor tiene via sus usuarios
            # (via consulta recursiva en get_visible_razon_social_ids)
            # =============================================
            for coordinador in coordinadores:
                db.add(
                    UserHierarchy(
                        parent_user_id=coordinador.id,
                        child_user_id=user.id,
                        assigned_by=admin_id,
                    )
                )

            # Emails y telefonos
            await _add_emails(user.id, row, db)
            await _add_phones(user.id, row, db)
            await db.flush()

            coord_names = ", ".join([c.username for c in coordinadores])
            resultados.append(
                FilaResultado(
                    hoja="supervisores",
                    fila=fila,
                    estado="ok",
                    mensaje=f"Supervisor creado y asignado a coordinador(es): '{coord_names}'",
                    username=username,
                )
            )

        except ValueError as e:
            await db.rollback()
            resultados.append(
                FilaResultado(
                    hoja="supervisores", fila=fila, estado="error", mensaje=str(e)
                )
            )
        except Exception as e:
            await db.rollback()
            resultados.append(
                FilaResultado(
                    hoja="supervisores",
                    fila=fila,
                    estado="error",
                    mensaje=f"Error inesperado: {str(e)}",
                )
            )

    return resultados


# =============================================
# PROCESAR USUARIOS
# =============================================
async def _process_usuarios(
    rows: list[dict], admin_id: int, db: AsyncSession
) -> list[FilaResultado]:
    resultados = []
    role_id = await _get_role_id("usuario", db)

    for i, row in enumerate(rows, start=2):
        fila = i
        try:
            name = safe_str(row.get("Name", "")).title()
            last_name = safe_str(row.get("LastName", "")).title()

            if not name:
                raise ValueError("Name es obligatorio")
            if not last_name:
                raise ValueError("LastName es obligatorio")

            middle_name = safe_str(row.get("MiddleName", "")).title() or None
            second_last_name = safe_str(row.get("SecondLastName", "")).title() or None

            # =============================================
            # Validar supervisores
            # Supervisor1 obligatorio, Supervisor2 opcional
            # Un usuario puede pertenecer a multiples supervisores
            # Herencia: supervisor ve todo lo que ve el usuario
            # (razon_social asignadas directamente en user_razon_social)
            # =============================================
            supervisores = []
            for sup_col in ["Supervisor1", "Supervisor2"]:
                sup_username = safe_str(row.get(sup_col, ""))
                if not sup_username:
                    if sup_col == "Supervisor1":
                        raise ValueError("Supervisor1 es obligatorio")
                    continue

                supervisor = await _get_user_by_username(sup_username, db)
                if supervisor is None:
                    raise ValueError(f"Supervisor '{sup_username}' no encontrado")
                if supervisor.role.name != "supervisor":
                    raise ValueError(f"'{sup_username}' no tiene rol de supervisor")
                if supervisor.id not in [s.id for s in supervisores]:
                    supervisores.append(supervisor)

            if not supervisores:
                raise ValueError("Debe tener al menos un supervisor asignado")

            # Generar username unico
            existing_usernames = await _get_existing_usernames(db)
            username = generate_username_user(name, last_name, existing_usernames)

            # Crear usuario
            user = _create_user_obj(
                name, middle_name, last_name, second_last_name, username, role_id
            )
            db.add(user)
            await db.flush()

            # =============================================
            # Jerarquia supervisor(es) -> usuario
            # El supervisor hereda automaticamente las razon_social
            # asignadas al usuario via user_razon_social
            # (via consulta recursiva en get_visible_razon_social_ids)
            # =============================================
            for supervisor in supervisores:
                db.add(
                    UserHierarchy(
                        parent_user_id=supervisor.id,
                        child_user_id=user.id,
                        assigned_by=admin_id,
                    )
                )

            # Emails y telefonos
            await _add_emails(user.id, row, db)
            await _add_phones(user.id, row, db)
            await db.flush()

            sup_names = ", ".join([s.username for s in supervisores])
            resultados.append(
                FilaResultado(
                    hoja="usuarios",
                    fila=fila,
                    estado="ok",
                    mensaje=f"Usuario creado y asignado a supervisor(es): '{sup_names}'",
                    username=username,
                )
            )

        except ValueError as e:
            await db.rollback()
            resultados.append(
                FilaResultado(
                    hoja="usuarios", fila=fila, estado="error", mensaje=str(e)
                )
            )
        except Exception as e:
            await db.rollback()
            resultados.append(
                FilaResultado(
                    hoja="usuarios",
                    fila=fila,
                    estado="error",
                    mensaje=f"Error inesperado: {str(e)}",
                )
            )

    return resultados


# =============================================
# PROCESAR ASIGNACIONES
# =============================================
async def _process_asignaciones(
    rows: list[dict], admin_id: int, db: AsyncSession
) -> list[FilaResultado]:
    resultados = []

    for i, row in enumerate(rows, start=2):
        fila = i
        try:
            username = safe_str(row.get("Username", ""))
            if not username:
                raise ValueError("Username es obligatorio")

            user = await _get_user_by_username(username, db)
            if user is None:
                raise ValueError(f"Usuario '{username}' no encontrado")
            if user.role.name != "usuario":
                raise ValueError(f"'{username}' no tiene rol de usuario")

            # =============================================
            # Procesar RazonSocial1, RazonSocial2, RazonSocial3
            # Las razon_social deben existir en BD
            # (creadas automaticamente via trigger desde sot_reportes)
            # Una vez asignadas el supervisor y coordinador
            # las heredan automaticamente via jerarquia recursiva
            # =============================================
            asignadas = []
            for rs_col in ["RazonSocial1", "RazonSocial2", "RazonSocial3"]:
                rs_name = safe_str(row.get(rs_col, ""))
                if not rs_name:
                    continue

                rs = await _get_razon_social_by_name(rs_name, db)
                if rs is None:
                    raise ValueError(
                        f"Razon social '{rs_name}' no encontrada. "
                        f"Debe existir en BD (cargada via sot_reportes)"
                    )

                # Verificar si ya existe la asignacion
                result = await db.execute(
                    select(UserRazonSocial).where(
                        UserRazonSocial.user_id == user.id,
                        UserRazonSocial.razon_social_id == rs.id,
                    )
                )
                existing = result.scalar_one_or_none()

                if existing:
                    if not existing.is_active:
                        existing.is_active = True
                        existing.assigned_by = admin_id
                    asignadas.append(rs_name)
                else:
                    db.add(
                        UserRazonSocial(
                            user_id=user.id, razon_social_id=rs.id, assigned_by=admin_id
                        )
                    )
                    asignadas.append(rs_name)

            await db.flush()

            resultados.append(
                FilaResultado(
                    hoja="asignaciones",
                    fila=fila,
                    estado="ok",
                    mensaje=f"Asignadas {len(asignadas)} razon(es) social(es) a '{username}'",
                    username=username,
                )
            )

        except ValueError as e:
            await db.rollback()
            resultados.append(
                FilaResultado(
                    hoja="asignaciones", fila=fila, estado="error", mensaje=str(e)
                )
            )
        except Exception as e:
            await db.rollback()
            resultados.append(
                FilaResultado(
                    hoja="asignaciones",
                    fila=fila,
                    estado="error",
                    mensaje=f"Error inesperado: {str(e)}",
                )
            )

    return resultados


# =============================================
# FUNCION PRINCIPAL
# =============================================
async def process_carga_masiva(
    content: bytes,
    admin_id: int,  # ← int directo, no User
    db: AsyncSession,
) -> CargaMasivaResponse:

    try:
        sheets = _parse_excel(content)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Error al leer el archivo Excel: {str(e)}",
        )

    resultados: list[FilaResultado] = []
    orden = ["coordinadores", "supervisores", "usuarios", "asignaciones"]

    for hoja in orden:
        if hoja not in sheets:
            continue
        rows = sheets[hoja]
        if not rows:
            continue

        if hoja == "coordinadores":
            res = await _process_coordinadores(rows, admin_id, db)
        elif hoja == "supervisores":
            res = await _process_supervisores(rows, admin_id, db)
        elif hoja == "usuarios":
            res = await _process_usuarios(rows, admin_id, db)
        elif hoja == "asignaciones":
            res = await _process_asignaciones(rows, admin_id, db)
        else:
            continue

        resultados.extend(res)

    await db.commit()

    total = len(resultados)
    exitosos = len([r for r in resultados if r.estado == "ok"])
    errores = len([r for r in resultados if r.estado == "error"])

    return CargaMasivaResponse(
        success=errores == 0,
        message=f"Carga completada: {exitosos} exitosos, {errores} con errores",
        total_procesados=total,
        total_exitosos=exitosos,
        total_errores=errores,
        detalle=resultados,
    )
