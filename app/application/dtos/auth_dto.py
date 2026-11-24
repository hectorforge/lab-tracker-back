from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class LoginDTO(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    username: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=1, max_length=100)

    @field_validator("username", mode="before")
    @classmethod
    def normalizar_username(cls, valor):
        return valor.strip().lower() if isinstance(valor, str) else valor


class TokenDTO(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    refresh_expires_in: int
    username: str
    rol: str
    avatar: Optional[str] = None


class RefreshDTO(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    refresh_token: str = Field(min_length=1, description="Token de refresco válido")


class RevokeDTO(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    refresh_token: str = Field(
        min_length=1, description="Token de refresco a revocar"
    )


class LogoutDTO(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    refresh_token: str | None = Field(
        default=None, description="Token de refresco a revocar al cerrar sesión"
    )


class UsuarioPerfilDTO(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    nombres: str
    apellidos: str
    correo: Optional[str] = None
    url_imagen: Optional[str] = None
    activo: bool
    rol_id: int
    rol: str
