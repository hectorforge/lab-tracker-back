from datetime import datetime
from typing import Optional

from sqlalchemy import Index
from sqlmodel import Field, Relationship, SQLModel

from app.domain.entities.comun import _ahora

if True:  # pragma: no cover - evita import circular en tiempo de ejecución
    from app.domain.entities.usuario import Usuario  # noqa: F401


class RefreshToken(SQLModel, table=True):
    """Token de refresco almacenado para rotación y revocación de sesiones."""

    __tablename__ = "refresh_tokens"
    __table_args__ = (
        Index("ix_refresh_tokens_usuario_id", "usuario_id"),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    usuario_id: int = Field(foreign_key="usuarios.id", nullable=False)
    jti: str = Field(max_length=255, unique=True, index=True, nullable=False)
    expires_at: datetime = Field(nullable=False)
    revocado_en: Optional[datetime] = Field(default=None, nullable=True)
    creado_en: datetime = Field(default_factory=_ahora, nullable=False)

    usuario: Optional["Usuario"] = Relationship(back_populates="refresh_tokens")

    def esta_revocado(self) -> bool:
        """Indica si el token de refresco ha sido revocado."""
        return self.revocado_en is not None

    def esta_expirado(self) -> bool:
        """Indica si el token de refresco ha expirado."""
        return datetime.now().replace(tzinfo=self.expires_at.tzinfo) > self.expires_at
