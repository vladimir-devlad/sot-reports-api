# app/main.py
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.database import AsyncSessionLocal
from app.routers import (
    auditoria,
    auth_razon_social,
    auth_users,
    carga_masiva,
    etl_logs,
    razon_social,
    roles,
    sot_reportes,
    user_emails,
    user_hierarchy,
    user_phones,
    user_razon_social,
    users,
)
from app.services.razon_social_service import sync_pending_passwords
from app.services.seed_service import seed_admin, seed_roles

# =============================================
# LOGGER
# =============================================
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# =============================================
# LIFESPAN — startup y shutdown
# =============================================
@asynccontextmanager
async def lifespan(app: FastAPI):
    # STARTUP
    logger.info("Iniciando API...")

    async with AsyncSessionLocal() as db:
        # 1. Sincronizar roles fijos (siempre primero)
        await seed_roles(db)

        # 2. Sincronizar usuario admin
        await seed_admin(db)

        # 3. Sincronizar passwords pendientes del trigger
        count = await sync_pending_passwords(db)

        await db.commit()

        if count > 0:
            logger.info(
                f"{count} razones sociales con password pendiente sincronizadas"
            )

    logger.info(f"API '{settings.APP_NAME} v{settings.APP_VERSION}' lista")
    yield

    # SHUTDOWN
    logger.info("Cerrando API...")


# =============================================
# INSTANCIA FASTAPI
# =============================================
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="""
    API para gestion de reportes SOT.
    Dos sistemas de login separados:
    - **/auth/users** → Usuarios internos (admin, coordinador, supervisor, usuario)
    - **/auth/razon-social** → Razones sociales (usuarios externos)
    """,
    docs_url="/docs" if settings.DEBUG else None,
    redoc_url="/redoc" if settings.DEBUG else None,
    openapi_url="/openapi.json" if settings.DEBUG else None,
    lifespan=lifespan,
)


# =============================================
# MIDDLEWARES
# =============================================
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ORIGINS_LIST,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["*"],
    expose_headers=["*"],
    max_age=600,
)


# =============================================
# MANEJO DE ERRORES GLOBAL
# =============================================
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Formatea errores de validacion de Pydantic de forma legible"""
    errors = []
    for error in exc.errors():
        errors.append(
            {
                "field": " -> ".join(str(e) for e in error["loc"]),
                "message": error["msg"],
                "type": error["type"],
            }
        )
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "success": False,
            "message": "Error de validacion en los datos enviados",
            "errors": errors,
        },
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Captura cualquier error no manejado"""
    logger.error(f"Error no manejado: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"success": False, "message": "Error interno del servidor"},
    )


# =============================================
# ROUTERS
# =============================================
API_PREFIX = "/api/v1"

app.include_router(auth_users.router, prefix=API_PREFIX)
app.include_router(auth_razon_social.router, prefix=API_PREFIX)
app.include_router(roles.router, prefix=API_PREFIX)
app.include_router(users.router, prefix=API_PREFIX)
app.include_router(user_emails.router, prefix=API_PREFIX)
app.include_router(user_phones.router, prefix=API_PREFIX)
app.include_router(user_hierarchy.router, prefix=API_PREFIX)
app.include_router(razon_social.router, prefix=API_PREFIX)
app.include_router(user_razon_social.router, prefix=API_PREFIX)
app.include_router(sot_reportes.router, prefix=API_PREFIX)
app.include_router(auditoria.router, prefix=API_PREFIX)
app.include_router(etl_logs.router, prefix=API_PREFIX)
app.include_router(carga_masiva.router, prefix=API_PREFIX)


# =============================================
# HEALTH CHECK
# =============================================
@app.get("/health", tags=["Health"])
async def health_check():
    """Verifica que la API esta corriendo"""
    return {
        "success": True,
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "ok",
    }


@app.get("/", tags=["Health"])
async def root():
    return {
        "success": True,
        "message": f"Bienvenido a {settings.APP_NAME} v{settings.APP_VERSION}",
    }
