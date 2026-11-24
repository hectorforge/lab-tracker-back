"""Contrato de la capa de aplicación para autenticación y gestión de sesiones."""

from abc import ABC, abstractmethod

from app.application.dtos import LoginDTO, RefreshDTO, RevokeDTO, TokenDTO, UsuarioDTO


class AbstractAuthService(ABC):
    """Operaciones de login, renovación y cierre de sesión."""

    @abstractmethod
    def login(self, data: LoginDTO) -> TokenDTO:
        """Valida credenciales y emite access token y refresh token.

        Args:
            data (LoginDTO): Username y contraseña en texto plano.

        Returns:
            TokenDTO: Access token, refresh token, tipo, vigencias, usuario y rol.

        Raises:
            UnauthorizedException: Si el usuario no existe, la contraseña
                es incorrecta o la cuenta está desactivada.
        """
        pass

    @abstractmethod
    def refresh(self, data: RefreshDTO) -> TokenDTO:
        """Renueva el access token usando un refresh token válido.

        Args:
            data (RefreshDTO): Token de refresco válido y no revocado.

        Returns:
            TokenDTO: Nuevo par de access token y refresh token (rotación).

        Raises:
            UnauthorizedException: Si el refresh token es inválido, expirado
                o revocado.
        """
        pass

    @abstractmethod
    def revoke(self, data: RevokeDTO) -> None:
        """Revoca un token de refresco específico.

        Args:
            data (RevokeDTO): Token de refresco a revocar.

        Returns:
            None

        Raises:
            UnauthorizedException: Si el refresh token no es válido.
        """
        pass

    @abstractmethod
    def obtener_usuario_actual(self, username: str) -> UsuarioDTO:
        """Devuelve los datos del usuario dueño del token.

        Args:
            username (str): Nombre de usuario extraído del token JWT.

        Returns:
            UsuarioDTO: Usuario autenticado.

        Raises:
            UnauthorizedException: Si la cuenta ya no existe o está inactiva.
        """
        pass
