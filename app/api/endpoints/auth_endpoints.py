"""Endpoints de autenticación y gestión de sesiones.

Incluye login, renovación de access token (refresh), revocación de refresh
token, cierre de sesión y consulta del usuario autenticado.
"""

from fastapi import APIRouter, Depends, status

from app.api import ApiResponse
from app.api.security import get_usuario_actual
from app.application.dtos import (
    LoginDTO,
    LogoutDTO,
    RefreshDTO,
    RevokeDTO,
    TokenDTO,
    UsuarioDTO,
)
from app.application.interfaces import AbstractAuthService
from app.application.services import AuthService
from app.domain.entities import Usuario
from app.infrastructure.database import get_session
from app.infrastructure.repositories import (
    RefreshTokenRepository,
    UsuarioRepository,
)
from sqlmodel import Session

router = APIRouter(prefix="/auth", tags=["Autenticación"])


def get_auth_service(session: Session = Depends(get_session)) -> AbstractAuthService:
    return AuthService(
        usuario_repo=UsuarioRepository(session),
        refresh_token_repo=RefreshTokenRepository(session),
    )


@router.post(
    "/login",
    response_model=ApiResponse[TokenDTO],
    status_code=status.HTTP_200_OK,
    summary="Iniciar sesión",
    description=(
        "Autentica a un usuario mediante su ``username`` y contraseña. "
        "Devuelve un par de tokens: ``access_token`` (vida corta, "
        "15 minutos por defecto) y ``refresh_token`` (vida larga, 7 días "
        "por defecto) para renovar la sesión sin volver a escribir credenciales."
    ),
    responses={
        200: {
            "description": "Inicio de sesión correcto.",
            "model": ApiResponse[TokenDTO],
        },
        401: {
            "description": "Credenciales inválidas o cuenta desactivada.",
            "model": ApiResponse[None],
        },
        429: {
            "description": "Límite de peticiones de login excedido.",
            "model": ApiResponse[None],
        },
    },
)
def login(
    data: LoginDTO,
    service: AbstractAuthService = Depends(get_auth_service),
):
    """Autentica al usuario y emite access token y refresh token."""
    return ApiResponse.ok(
        service.login(data),
        message="Inicio de sesión correcto.",
        status=status.HTTP_200_OK,
    )


@router.post(
    "/refresh",
    response_model=ApiResponse[TokenDTO],
    status_code=status.HTTP_200_OK,
    summary="Renovar access token",
    description=(
        "Genera un nuevo access token usando un ``refresh_token`` válido y "
        "no revocado. Se aplica rotación de refresh tokens: el usado se "
        "revoca y se emite uno nuevo."
    ),
    responses={
        200: {"description": "Tokens renovados.", "model": ApiResponse[TokenDTO]},
        401: {
            "description": "Refresh token inválido, expirado o revocado.",
            "model": ApiResponse[None],
        },
    },
)
def refresh(
    data: RefreshDTO,
    service: AbstractAuthService = Depends(get_auth_service),
):
    """Renueva el access token mediante un refresh token válido."""
    return ApiResponse.ok(
        service.refresh(data),
        message="Tokens renovados correctamente.",
        status=status.HTTP_200_OK,
    )


@router.post(
    "/revoke",
    response_model=ApiResponse[None],
    status_code=status.HTTP_200_OK,
    summary="Revocar refresh token",
    description="Revoca un token de refresco específico para invalidar la sesión.",
    responses={
        200: {"description": "Token revocado.", "model": ApiResponse[None]},
        401: {
            "description": "Refresh token inválido o expirado.",
            "model": ApiResponse[None],
        },
    },
)
def revoke(
    data: RevokeDTO,
    service: AbstractAuthService = Depends(get_auth_service),
):
    """Revoca un refresh token concreto."""
    service.revoke(data)
    return ApiResponse.ok(
        None,
        message="Token de refresco revocado correctamente.",
        status=status.HTTP_200_OK,
    )


@router.post(
    "/logout",
    response_model=ApiResponse[None],
    status_code=status.HTTP_200_OK,
    summary="Cerrar sesión",
    description="Revoca el refresh token proporcionado (si se envía) y cierra la sesión del usuario.",
    responses={
        200: {"description": "Sesión cerrada.", "model": ApiResponse[None]},
        401: {
            "description": "Refresh token inválido (si se envió).",
            "model": ApiResponse[None],
        },
    },
)
def logout(
    data: LogoutDTO,
    service: AbstractAuthService = Depends(get_auth_service),
):
    """Cierra la sesión revocando el refresh token."""
    if data.refresh_token:
        from app.application.dtos import RevokeDTO

        service.revoke(RevokeDTO(refresh_token=data.refresh_token))
    return ApiResponse.ok(
        None,
        message="Sesión cerrada correctamente.",
        status=status.HTTP_200_OK,
    )


@router.get(
    "/me",
    response_model=ApiResponse[UsuarioDTO],
    status_code=status.HTTP_200_OK,
    summary="Usuario autenticado",
    description=(
        "Devuelve los datos del usuario autenticado a partir del access token "
        "enviado en el header ``Authorization: Bearer <token>``."
    ),
    responses={
        200: {"description": "Usuario obtenido.", "model": ApiResponse[UsuarioDTO]},
        401: {
            "description": "Token faltante, inválido, expirado o cuenta inactiva.",
            "model": ApiResponse[None],
        },
    },
)
def usuario_actual(
    usuario: Usuario = Depends(get_usuario_actual),
    service: AbstractAuthService = Depends(get_auth_service),
):
    """Devuelve el perfil del usuario autenticado."""
    return ApiResponse.ok(
        service.obtener_usuario_actual(usuario.username),
        message="Usuario autenticado obtenido correctamente.",
    )
