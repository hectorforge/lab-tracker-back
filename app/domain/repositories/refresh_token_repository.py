"""Contrato de persistencia para la entidad :class:`RefreshToken`."""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Optional

from app.domain.entities import RefreshToken


class AbstractRefreshTokenRepository(ABC):
    """Puerto de salida para tokens de refresco (rotación y revocación)."""

    @abstractmethod
    def create(self, obj: RefreshToken) -> RefreshToken:
        """Persiste un token de refresco nuevo.

        Args:
            obj (RefreshToken): Entidad con jti, usuario_id y expiración.

        Returns:
            RefreshToken: Token de refresco creado.
        """
        pass

    @abstractmethod
    def obtener_por_jti(self, jti: str) -> Optional[RefreshToken]:
        """Busca un token de refresco por su identificador JTI.

        Args:
            jti (str): Identificador único del token.

        Returns:
            Optional[RefreshToken]: Token encontrado o ``None``.
        """
        pass

    @abstractmethod
    def revocar(self, jti: str) -> None:
        """Marca un token de refresco como revocado.

        Args:
            jti (str): Identificador único del token a revocar.

        Returns:
            None
        """
        pass

    @abstractmethod
    def revocar_todos_por_usuario(self, usuario_id: int) -> None:
        """Revoca todos los tokens de refresco de un usuario.

        Args:
            usuario_id (int): Identificador del usuario.

        Returns:
            None
        """
        pass

    @abstractmethod
    def eliminar_expirados(self, antes_de: datetime) -> int:
        """Elimina tokens de refresco expirados antes de una fecha.

        Args:
            antes_de (datetime): Fecha límite de expiración.

        Returns:
            int: Cantidad de tokens eliminados.
        """
        pass
