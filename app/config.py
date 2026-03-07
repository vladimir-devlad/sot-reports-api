from functools import lru_cache

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # =============================================
    # BASE DE DATOS
    # =============================================
    DB_HOST: str
    DB_PORT: int = 5432
    DB_NAME: str
    DB_USER: str
    DB_PASSWORD: str

    @property
    def DATABASE_URL(self) -> str:
        return (
            f"postgresql+asyncpg://"
            f"{self.DB_USER}:{self.DB_PASSWORD}"
            f"@{self.DB_HOST}:{self.DB_PORT}"
            f"/{self.DB_NAME}"
        )

    # =============================================
    # JWT USERS INTERNOS
    # =============================================
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    JWT_REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # =============================================
    # JWT RAZON SOCIAL
    # =============================================
    JWT_RS_SECRET_KEY: str
    JWT_RS_ALGORITHM: str = "HS256"
    JWT_RS_ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    JWT_RS_REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # =============================================
    # CONTRASENAS POR DEFECTO
    # =============================================
    DEFAULT_PASSWORD_USERS: str
    DEFAULT_PASSWORD_RAZON_SOCIAL: str

    # =============================================
    # CONFIGURACION GENERAL
    # =============================================
    APP_NAME: str = "SOT API"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    ALLOWED_ORIGINS: str = "http://localhost:3000"

    # =============================================
    # ADMINISTRADOR POR DEFECTO
    # =============================================
    ADMIN_USERNAME: str = "admin"
    ADMIN_PASSWORD: str
    ADMIN_NAME: str = "Administrador"
    ADMIN_LAST_NAME: str = "Sistema"

    @property
    def ORIGINS_LIST(self) -> list[str]:
        return [origin.strip() for origin in self.ALLOWED_ORIGINS.split(",")]

    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    return Settings()


# instancia global
settings = get_settings()
