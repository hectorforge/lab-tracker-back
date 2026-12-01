from datetime import datetime, timedelta, timezone

from app.application.dtos import LoginDTO, RefreshDTO, RevokeDTO, TokenDTO, UsuarioDTO
from app.application.interfaces import AbstractAuthService
from app.application.security import (
    crear_token_acceso,
    crear_token_refresco,
    decodificar_token,
    extraer_usuario_y_rol,
)
from app.domain.entities import RefreshToken
from app.domain.exceptions import (
    RefreshTokenExpiradoException,
    RefreshTokenInvalidoException,
    TokenInvalidoException,
    UnauthorizedException,
)
from app.domain.repositories import (
    AbstractRefreshTokenRepository,
    AbstractUsuarioRepository,
)
from app.domain.security import hash_password, verify_password


class AuthService(AbstractAuthService):
    def __init__(
        self,
        usuario_repo: AbstractUsuarioRepository,
        refresh_token_repo: AbstractRefreshTokenRepository,
    ):
        self.usuario_repo = usuario_repo
        self.refresh_token_repo = refresh_token_repo

    def login(self, data: LoginDTO) -> TokenDTO:
        usuario = self.usuario_repo.get_by_username(data.username)

        # Verificar si la cuenta está bloqueada
        if usuario and usuario.esta_bloqueado:
            raise UnauthorizedException(
                f"La cuenta está bloqueada hasta {usuario.bloqueado_hasta.strftime('%d/%m/%Y %H:%M')}. "
                "Intente nuevamente más tarde."
            )

        if not usuario or not verify_password(data.password, usuario.password_hash):
            # Incrementar intentos fallidos y guardar
            usuario.incrementar_intentos_fallidos()
            self.usuario_repo.update(usuario)  # type: ignore[attr-slot]
            raise UnauthorizedException("Usuario o contraseña incorrectos.")
        if not usuario.activo:
            raise UnauthorizedException("La cuenta de usuario está desactivada.")
        if not usuario.rol or not usuario.rol.es_activo:
            raise UnauthorizedException("El rol asignado no está activo.")

        # Reiniciar contador de intentos fallidos tras login exitoso
        usuario.reiniciar_intentos_fallidos()
        self.usuario_repo.update(usuario)  # type: ignore[attr-slot]

        # Revocar refresh tokens previos del usuario (una sesión activa por usuario)
        self.refresh_token_repo.revocar_todos_por_usuario(usuario.id)

        access_token, access_expires = crear_token_acceso(
            usuario.username, usuario.rol.nombre, usuario.url_imagen
        )
        refresh_token, refresh_expires, jti = crear_token_refresco(
            usuario.username, usuario.rol.nombre
        )

        self.refresh_token_repo.create(
            RefreshToken(
                usuario_id=usuario.id,
                jti=jti,
                expires_at=datetime.now(timezone.utc)
                + timedelta(minutes=refresh_expires / 60),
            )
        )

        return TokenDTO(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=access_expires,
            refresh_expires_in=refresh_expires,
            username=usuario.username,
            rol=usuario.rol.nombre,
            avatar=usuario.url_imagen,
        )

    def refresh(self, data: RefreshDTO) -> TokenDTO:
        try:
            payload = decodificar_token(
                data.refresh_token, tipo_esperado="refresh"
            )
        except RefreshTokenExpiradoException:
            raise UnauthorizedException("El token de refresco ha expirado.")
        except RefreshTokenInvalidoException:
            raise UnauthorizedException("El token de refresco no es válido.")

        username, rol, _avatar = extraer_usuario_y_rol(payload)
        jti = payload.get("jti")
        if not jti:
            raise RefreshTokenInvalidoException("El refresh token no contiene JTI.")

        token_existente = self.refresh_token_repo.obtener_por_jti(jti)
        if (
            not token_existente
            or token_existente.esta_revocado()
            or token_existente.usuario.username != username
        ):
            raise RefreshTokenInvalidoException(
                "El token de refresco no es válido o ha sido revocado."
            )

        # Rotación: revocar el usado y crear uno nuevo
        self.refresh_token_repo.revocar(jti)

        usuario = self.usuario_repo.get_by_username(username)
        if not usuario or not usuario.activo:
            raise UnauthorizedException("La cuenta de usuario no está activa.")

        access_token, access_expires = crear_token_acceso(
            usuario.username, usuario.rol.nombre, usuario.url_imagen
        )
        nuevo_refresh, nuevo_refresh_expires, nuevo_jti = crear_token_refresco(
            usuario.username, usuario.rol.nombre
        )

        self.refresh_token_repo.create(
            RefreshToken(
                usuario_id=usuario.id,
                jti=nuevo_jti,
                expires_at=datetime.now(timezone.utc)
                + timedelta(minutes=nuevo_refresh_expires / 60),
            )
        )

        return TokenDTO(
            access_token=access_token,
            refresh_token=nuevo_refresh,
            token_type="bearer",
            expires_in=access_expires,
            refresh_expires_in=nuevo_refresh_expires,
            username=usuario.username,
            rol=usuario.rol.nombre,
            avatar=usuario.url_imagen,
        )

    def revoke(self, data: RevokeDTO) -> None:
        try:
            payload = decodificar_token(
                data.refresh_token, tipo_esperado="refresh"
            )
        except RefreshTokenExpiradoException:
            raise UnauthorizedException("El token de refresco ha expirado.")
        except RefreshTokenInvalidoException:
            raise UnauthorizedException("El token de refresco no es válido.")

        jti = payload.get("jti")
        if jti:
            self.refresh_token_repo.revocar(jti)

    def obtener_usuario_actual(self, username: str) -> UsuarioDTO:
        usuario = self.usuario_repo.get_by_username(username)
        if not usuario or not usuario.activo:
            raise UnauthorizedException("El usuario autenticado ya no está activo.")
        return UsuarioDTO.model_validate(usuario)
