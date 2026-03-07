from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.config import settings

# =============================================
# MOTOR ASYNC
# =============================================
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,  # muestra SQL en consola solo en DEBUG
    pool_size=10,  # conexiones simultaneas
    max_overflow=20,  # conexiones extra en picos
    pool_pre_ping=True,  # verifica conexion antes de usarla
    pool_recycle=3600,  # recicla conexiones cada 1 hora
)

# =============================================
# SESION ASYNC
# =============================================
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,  # evita lazy loading post-commit
    autocommit=False,
    autoflush=False,
)


# =============================================
# BASE DECLARATIVA
# =============================================
class Base(DeclarativeBase):
    pass


# =============================================
# DEPENDENCY: sesion por request
# =============================================
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
