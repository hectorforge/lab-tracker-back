from datetime import datetime, timedelta, timezone
from typing import TYPE_CHECKING, Optional

from sqlmodel import Field, Relationship, SQLModel

from app.domain.entities.comun import PATRON_CORREO, PATRON_CODIGO, _ahora

if TYPE_CHECKING:
    from app.domain.entities.refresh_token import RefreshToken
    from app.domain.entities.rol import Rol


class Usuario(SQLModel, table=True):
    """Cuenta interna con la que se autentica el personal del laboratorio."""

    __tablename__ = "usuarios"

    id: Optional[int] = Field(default=None, primary_key=True)
    username: str = Field(max_length=50, unique=True, index=True, nullable=False)
    nombres: str = Field(max_length=100, nullable=False)
    apellidos: str = Field(max_length=100, nullable=False)
    correo: Optional[str] = Field(default=None, max_length=150, index=True)
    password_hash: str = Field(max_length=255, nullable=False)
    url_imagen: Optional[str] = Field(default=None, max_length=500)
    activo: bool = Field(default=True, nullable=False)
    rol_id: int = Field(foreign_key="roles.id", nullable=False)
    creado_en: datetime = Field(default_factory=_ahora, nullable=False)
    actualizado_en: datetime = Field(default_factory=_ahora, nullable=False)
    intentos_fallidos: int = Field(default=0, nullable=False)
    bloqueado_hasta: Optional[datetime] = Field(default=None, nullable=True)

    rol: Optional["Rol"] = Relationship(back_populates="usuarios")
    refresh_tokens: list["RefreshToken"] = Relationship(back_populates="usuario")

    def validar(self) -> None:
        if not PATRON_CODIGO.match(self.username.strip().upper()):
            raise ValueError("El username solo admite letras, números, - y _.")
        if self.correo and not PATRON_CORREO.match(self.correo.strip().lower()):
            raise ValueError("El correo no tiene un formato válido.")

    def incrementar_intentos_fallidos(self) -> None:
        """Incrementa el contador de intentos fallidos y bloquea si alcanza 3."""
        self.intentos_fallidos += 1
        if self.intentos_fallidos >= 3:
            self.bloqueado_hasta = datetime.now(timezone.utc) + timedelta(minutes=30)
        # Asegurar que el campo no sea None para la base de datos
        if self.bloqueado_hasta is None:
            self.bloqueado_hasta = datetime.now(timezone.utc) + timedelta(days=1)

    def reiniciar_intentos_fallidos(self) -> None:
        """Resetea el contador de intentos fallidos tras un login exitoso."""
        self.intentos_fallidos = 0
        self.bloqueado_hasta = None

    @property
    def esta_bloqueado(self) -> bool:
        """Consulta si la cuenta está actualmente bloqueada."""
        if self.bloqueado_hasta is None:
            return False
        return datetime.now(timezone.utc) < self.bloqueado_hasta
