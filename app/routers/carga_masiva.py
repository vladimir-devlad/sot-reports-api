# app/routers/carga_masiva.py
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies.roles import require_admin
from app.models.user import User
from app.schemas.carga_masiva import CargaMasivaResponse
from app.services.carga_masiva_service import process_carga_masiva

router = APIRouter(prefix="/carga-masiva", tags=["Carga Masiva"])

ALLOWED_EXTENSIONS = {"xlsx", "xls"}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB


@router.post("/usuarios", response_model=CargaMasivaResponse)
async def cargar_usuarios(
    file: UploadFile = File(...),
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """
    Carga masiva de usuarios desde Excel. Solo administrador.

    El Excel debe tener las siguientes hojas en orden:
    - **coordinadores**: Name, MiddleName, LastName, SecondLastName, Email1, Email2, Phone1, Phone2
    - **supervisores**: Name, MiddleName, LastName, SecondLastName, Email1, Email2, Phone1, Phone2, Coordinador
    - **usuarios**: Name, MiddleName, LastName, SecondLastName, Email1, Email2, Phone1, Phone2, Supervisor
    - **asignaciones**: Username, RazonSocial1, RazonSocial2, RazonSocial3
    """
    extension = file.filename.split(".")[-1].lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Formato no permitido. Use: {', '.join(ALLOWED_EXTENSIONS)}",
        )

    content = await file.read()

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El archivo supera el tamaño maximo permitido de 10MB",
        )

    # Pasar admin_id como int, no el objeto User
    return await process_carga_masiva(content, current_user.id, db)
