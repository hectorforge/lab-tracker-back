"""Generación y validación de tokens JWT (capa de aplicación).

Incluye generación de ``access token`` (vida corta) y ``refresh token``
(vida larga, almacenado en BD para rotación y revocación).
"""

from datetime import datetime, timedelta, timezone
from typing import Optional

import jwt

from app.domain.entities import RefreshToken
from app.domain.exceptions.codigo_error import CodigoError
from app.domain.exceptions import (
    RefreshTokenExpiradoException,
    RefreshTokenInvalidoException,
    TokenExpiradoException,
    TokenInvalidoException,
    UnauthorizedException,
)
from app.infrastructure.database.config import settings


def crear_token_acceso(username: str, rol: str, avatar: Optional[str] = None) -> tuple[str, int]:
    """Genera un access token JWT de vida corta.

    Args:
        username (str): Nombre de usuario (claim ``sub``).
        rol (str): Nombre del rol (claim ``rol``).
        avatar (Optional[str]): URL de la foto del usuario (claim ``avatar``).

    Returns:
        tuple[str, int]: Token codificado y segundos de vigencia.
    """
    vigencia = timedelta(minutes=settings.JWT_ACCESS_EXPIRE_MINUTES)
    ahora = datetime.now(timezone.utc)
    payload: dict = {
        "sub": username,
        "rol": rol,
        "iat": ahora,
        "exp": ahora + vigencia,
        "typ": "access",
    }
    if avatar:
        payload["avatar"] = avatar
    token = jwt.encode(
        payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM
    )
    return token, int(vigencia.total_seconds())


def crear_token_refresco(username: str, rol: str) -> tuple[str, int, str]:
    """Genera un refresh token JWT de vida larga y su identificador JTI.

    Args:
        username (str): Nombre de usuario (claim ``sub``).
        rol (str): Nombre del rol (claim ``rol``).

    Returns:
        tuple[str, int, str]: Token codificado, segundos de vigencia y JTI.
    """
    vigencia = timedelta(minutes=settings.JWT_REFRESH_EXPIRE_MINUTES)
    ahora = datetime.now(timezone.utc)
    jti = str(datetime.timestamp(ahora)) + username  # identificador único simple
    payload = {
        "sub": username,
        "rol": rol,
        "jti": jti,
        "iat": ahora,
        "exp": ahora + vigencia,
        "typ": "refresh",
    }
    token = jwt.encode(
        payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM
    )
    return token, int(vigencia.total_seconds()), jti


def decodificar_token(token: str, tipo_esperado: str = "access") -> dict:
    """Valida firma, vigencia y tipo de un token JWT.

    Args:
        token (str): Token JWT recibido en el header ``Authorization``.
        tipo_esperado (str): Tipo esperado (``access`` o ``refresh``).

    Returns:
        dict: Payload decodificado.

    Raises:
        TokenInvalidoException: Si el token no es válido o el tipo no coincide.
        TokenExpiradoException: Si el token ha expirado.
        RefreshTokenInvalidoException: Si es un refresh token inválido.
        RefreshTokenExpiradoException: Si el refresh token ha expirado.
    """
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
        )
    except jwt.ExpiredSignatureError:
        if tipo_esperado == "refresh":
            raise RefreshTokenExpiradoException()
        raise TokenExpiradoException()
    except jwt.InvalidTokenError:
        if tipo_esperado == "refresh":
            raise RefreshTokenInvalidoException()
        raise TokenInvalidoException()

    if payload.get("typ") != tipo_esperado:
        if tipo_esperado == "refresh":
            raise RefreshTokenInvalidoException()
        raise TokenInvalidoException()

    return payload


def extraer_usuario_y_rol(payload: dict) -> tuple[str, str, Optional[str]]:
    """Extrae username, rol y avatar del payload de un token decodificado.

    Args:
        payload (dict): Payload del JWT.

    Returns:
        tuple[str, str, Optional[str]]: username, rol y avatar (puede ser None).
    """
    username = payload.get("sub")
    rol = payload.get("rol")
    avatar = payload.get("avatar")
    if not username or not rol:
        raise TokenInvalidoException("El token no contiene usuario ni rol.")
    return username, rol, avatar
