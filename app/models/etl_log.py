# app/models/etl_log.py
from sqlalchemy import TIMESTAMP, Column, Integer, String, text

from app.database import Base


class EtlLog(Base):
    __tablename__ = "etl_logs"

    id = Column(Integer, primary_key=True, index=True)
    total_registros = Column(Integer, nullable=False, server_default=text("0"))
    registros_nuevos_razon_social = Column(
        Integer, nullable=False, server_default=text("0")
    )
    iniciado_at = Column(TIMESTAMP, nullable=False, server_default=text("now()"))
    finalizado_at = Column(TIMESTAMP, nullable=True)
    estado = Column(String(20), nullable=False, server_default=text("'en_proceso'"))

    def __repr__(self) -> str:
        return (
            f"<EtlLog id={self.id} estado={self.estado} total={self.total_registros}>"
        )
