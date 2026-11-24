from typing import Any, Dict, List, Optional

from app.domain.exceptions.codigo_error import CodigoError


class AppException(Exception):
    """Base de las excepciones de la aplicación.

    Los servicios lanzan estas excepciones en lugar de HTTPException para
    mantenerse desacoplados de FastAPI. Los handlers las traducen a
    :class:`app.api.api_response.ApiResponse`.
    """

    status_code: int = 500
    code: str = CodigoError.ERROR_INTERNO
    message: str = "Error interno del servidor."

    def __init__(
        self,
        message: Optional[str] = None,
        details: Any = None,
        errors: Optional[List[Dict[str, Any]]] = None,
    ):
        self.message = message or self.message
        self.details = details
        self.errors = errors or []
        super().__init__(self.message)


class BadRequestException(AppException):
    status_code = 400
    code = CodigoError.SIN_DATOS
    message = "La solicitud contiene datos inválidos."


class ValidationException(AppException):
    status_code = 400
    code = CodigoError.FORMATO_INVALIDO
    message = "No se cumplieron las validaciones de negocio."


class FileValidationException(AppException):
    status_code = 400
    code = CodigoError.ARCHIVO_INVALIDO
    message = "El archivo proporcionado no cumple el formato requerido."


class UnauthorizedException(AppException):
    status_code = 401
    code = CodigoError.TOKEN_FALTANTE
    message = "Se requiere autenticación."


class TokenInvalidoException(AppException):
    status_code = 401
    code = CodigoError.TOKEN_INVALIDO
    message = "El token de acceso no es válido."


class TokenExpiradoException(AppException):
    status_code = 401
    code = CodigoError.TOKEN_EXPIRADO
    message = "El token de acceso ha expirado."


class TokenRevocadoException(AppException):
    status_code = 401
    code = CodigoError.TOKEN_REVOCADO
    message = "El token de acceso ha sido revocado."


class RefreshTokenInvalidoException(AppException):
    status_code = 401
    code = CodigoError.REFRESH_TOKEN_INVALIDO
    message = "El token de refresco no es válido."


class RefreshTokenExpiradoException(AppException):
    status_code = 401
    code = CodigoError.REFRESH_TOKEN_EXPIRADO
    message = "El token de refresco ha expirado."


class ForbiddenException(AppException):
    status_code = 403
    code = CodigoError.SIN_PERMISOS
    message = "No tiene permisos para realizar esta acción."


class NotFoundException(AppException):
    status_code = 404
    code = CodigoError.RECURSO_NO_ENCONTRADO
    message = "El recurso solicitado no existe."


class UsuarioNoEncontradoException(AppException):
    status_code = 404
    code = CodigoError.USUARIO_NO_ENCONTRADO
    message = "El usuario solicitado no existe."


class RolNoEncontradoException(AppException):
    status_code = 404
    code = CodigoError.ROL_NO_ENCONTRADO
    message = "El rol solicitado no existe."


class LaboratorioNoEncontradoException(AppException):
    status_code = 404
    code = CodigoError.LABORATORIO_NO_ENCONTRADO
    message = "El laboratorio solicitado no existe."


class EquipoNoEncontradoException(AppException):
    status_code = 404
    code = CodigoError.EQUIPO_NO_ENCONTRADO
    message = "El equipo solicitado no existe."


class AlumnoNoEncontradoException(AppException):
    status_code = 404
    code = CodigoError.ALUMNO_NO_ENCONTRADO
    message = "El alumno solicitado no existe."


class HorarioNoEncontradoException(AppException):
    status_code = 404
    code = CodigoError.HORARIO_NO_ENCONTRADO
    message = "El horario solicitado no existe."


class IncidenteNoEncontradoException(AppException):
    status_code = 404
    code = CodigoError.INCIDENTE_NO_ENCONTRADO
    message = "El incidente solicitado no existe."


class MatriculaNoEncontradaException(AppException):
    status_code = 404
    code = CodigoError.MATRICULA_NO_ENCONTRADA
    message = "La matrícula solicitada no existe."


class LicenciaNoEncontradaException(AppException):
    status_code = 404
    code = CodigoError.LICENCIA_NO_ENCONTRADA
    message = "La licencia solicitada no existe."


class TipoEquipoNoEncontradoException(AppException):
    status_code = 404
    code = CodigoError.TIPO_EQUIPO_NO_ENCONTRADO
    message = "El tipo de equipo solicitado no existe."


class WorkstationNoEncontradaException(AppException):
    status_code = 404
    code = CodigoError.WORKSTATION_NO_ENCONTRADA
    message = "La workstation solicitada no existe."


class ConflictException(AppException):
    status_code = 409
    code = CodigoError.RECURSO_EN_CONFLICTO
    message = "El recurso entra en conflicto con el estado actual."


class CodigoDuplicadoException(AppException):
    status_code = 409
    code = CodigoError.CODIGO_DUPLICADO
    message = "El código ya está registrado."


class UsernameDuplicadoException(AppException):
    status_code = 409
    code = CodigoError.USERNAME_DUPLICADO
    message = "El username ya pertenece a otro usuario."


class CorreoDuplicadoException(AppException):
    status_code = 409
    code = CodigoError.CORREO_DUPLICADO
    message = "El correo ya pertenece a otro usuario."


class RolEnUsoException(AppException):
    status_code = 409
    code = CodigoError.ROL_EN_USO
    message = "No se puede eliminar un rol que tiene usuarios asignados."


class BusinessRuleException(AppException):
    status_code = 422
    code = CodigoError.REGLA_NEGOCIO_VIOLADA
    message = "No se cumple una regla de negocio."


class CapacidadInsuficienteException(AppException):
    status_code = 422
    code = CodigoError.CAPACIDAD_INSUFICIENTE
    message = "No hay capacidad disponible para esta operación."


class HorarioSolapadoException(AppException):
    status_code = 422
    code = CodigoError.HORARIO_SOLAPADO
    message = "Ya existe un horario activo que se solapa con el rango solicitado."


class LicenciaVencidaActivaException(AppException):
    status_code = 422
    code = CodigoError.LICENCIA_VENCIDA_ACTIVA
    message = "Una licencia vencida no puede permanecer activa."


class AlumnoYaMatriculadoException(AppException):
    status_code = 422
    code = CodigoError.ALUMNO_YA_MATRICULADO
    message = "El alumno ya está matriculado en este horario."


class DatabaseException(AppException):
    status_code = 500
    code = CodigoError.ERROR_BASE_DE_DATOS
    message = "Ocurrió un error al acceder a la base de datos."


class ReportGenerationException(AppException):
    status_code = 500
    code = CodigoError.ERROR_GENERANDO_REPORTE
    message = "Ocurrió un error al generar el reporte solicitado."


class FormatoReporteNoSoportadoException(AppException):
    status_code = 500
    code = CodigoError.FORMATO_REPORTE_NO_SOPORTADO
    message = "El formato de reporte solicitado no es soportado."


class ExternalServiceException(AppException):
    status_code = 502
    code = CodigoError.SERVICIO_EXTERNO_ERROR
    message = "Un servicio externo no respondió correctamente."


class ServiceUnavailableException(AppException):
    status_code = 503
    code = CodigoError.SERVICIO_NO_DISPONIBLE
    message = "El servicio no está disponible temporalmente."


class RateLimitExceededException(AppException):
    status_code = 429
    code = CodigoError.LIMITE_PETICIONES_EXCEDIDO
    message = "Demasiadas peticiones. Intente nuevamente en unos segundos."
