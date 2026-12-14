# Principios de Programación Orientada a Objetos (POO) en el Proyecto Lab Tracker

Este documento identifica y explica los pilares de la Programación Orientada a Objetos aplicados en el sistema de gestión de laboratorios, identificando dónde se manifiestan en el código y proporcionando ejemplos concretos.

## 1. Abstracción

### ¿Qué es?
La abstracción consiste en ocultar la complejidad interna de los objetos y exponer solo las funcionalidades esenciales al usuario. En nuestro proyecto, esto se logra a través de interfaces y clases base que definen contratos sin implementar detalles innecesarios.

### Aplicación en el proyecto

#### a) Interfaces de repositorios (`app/domain/repositories/`)
Los repositorios definen interfaces abstractas que ocultan la implementación SQL bajo operaciones de alto nivel.

**Archivo:** `app/domain/repositories/equipo_repository.py`

```python
from typing import List, Optional
from app.domain.entities import Equipo

class AbstractEquipoRepository:
    def listar(self, paginacion, laboratorio_id=None, categoria=None) -> Pagina[Equipo]: ...
    def obtener(self, id: int) -> Optional[Equipo]: ...
    def crear(self, entidad: Equipo) -> Equipo: ...
    def actualizar(self, entidad: Equipo) -> Equipo: ...
    def eliminar(self, id: int) -> None: ...
```

**¿Dónde se aplica?** El cliente (endpoints) siempre interactúa con `AbstractEquipoRepository`, sin importar si la implementación real es `EquipoRepositoryImpl` usando SQLModel o cualquier otro sistema de persistencia. Esto permite cambiar la base de datos o agregar caché sin afectar la lógica de negocio.

#### b) Entidades domain con comportamiento limitado
Las entidades `Usuario`, `Equipo`, `Laboratorio` encapsulan sus datos y validaciones, ocultando la lógica de negocio compleja en servicios.

**Archivo:** `app/domain/entities/usuario.py`

```python
class Usuario(SQLModel, table=True):
    __tablename__ = "usuarios"
    
    username: str = Field(max_length=50, unique=True, index=True, nullable=False)
    password_hash: str = Field(max_length=255, nullable=False)
    activo: bool = Field(default=True, nullable=False)
    rol_id: int = Field(foreign_key="roles.id", nullable=False)
    
    def validar(self) -> None:
        """Validación mínima del username y email."""
        if not PATRON_CODIGO.match(self.username.strip().upper()):
            raise ValueError("El username solo admite letras, números, - y _.")
```

**¿Dónde se aplica?** El `validar()` method encapsula la lógica de formato, y el endpoint no necesita conocer los detalles de qué caracteres son válidos: solo llama a `validar()` y captura la excepción.

### Ejemplo de uso en endpoints
Cuando un usuario intenta registrarse, el endpoint llama al servicio que a su vez usa el repositorio, sin necesidad de saber si usa PostgreSQL, SQLite o MySQL.

## 2. Polimorfismo

### ¿Qué es?
El polimorfismo permite que objetos de diferentes clases sean tratados como objetos de una clase común, cada uno respondiendo de manera específica al mismo mensaje. En el proyecto se manifiesta a través de herencias y sobrescritura de métodos.

### Aplicación en el proyecto

#### a) Jerarquía de roles con polimorfismo
Los roles son un excelente ejemplo de polimorfismo: todos los roles comparten la interfaz básica (`es_activo()`) pero se comportan de manera diferente.

**Archivo:** `app/domain/entities/rol.py` (inferred from context)

```python
# En app/domain/entities/enums.py
class RolNombre(str, Enum):
    ADMINISTRADOR = "administrador"
    GESTION_LABORATORIOS = "gestion_laboratorios"  
    DOCENTE = "docente"

class Rol(SQLModel, table=True):
    nombre: RolNombre = Field(unique=True, nullable=False)
    descripcion: str
    es_activo: bool = Field(default=True, nullable=False)
    
    def verificar_permiso(self, permiso: str) -> bool:
        """Cada rol decide qué permisos tiene."""
        raise NotImplementedError("Subclasses deben implementar este método")
```

**Implementación concreta** (mostrada en security.py):

```python
# app/api/security.py
def requiere_roles(*roles_permitidos: RolNombre):
    """Decorator que usa polimorfismo: any role that matches is allowed."""
    def dependency(usuario: Usuario = Depends(get_usuario_actual)) -> bool:
        if usuario.rol and usuario.rol.nombre in roles_permitidos:
            return True
        raise ForbiddenException("No tiene los roles requeridos.")
    return dependency
```

**¿Dónde se aplica?** 
- `requiere_admin` verifica que el rol sea `ADMINISTRADOR`
- `requiere_lectura` acepta `ADMINISTRADOR`, `GESTION_LABORATORIOS` o `DOCENTE`
- `requiere_admin_o_gestion` acepta `ADMINISTRADOR` o `GESTION_LABORATORIOS`

Cada rol puede tener su propia lógica de permiso sin que el sistema necesite conocer el tipo específico con antelación.

#### b) Polimorfismo en reportes
Los diferentes tipos de reportes (equipos, incidencias, horarios, matrículas, laboratorios) comparten la misma interfaz de llamada pero generan estructuras diferentes.

**Archivo:** `app/application/interfaces/reporte_service.py`

```python
from app.application.dtos import ResultadoReporteDTO

class AbstractReporteService:
    def reporte_equipos(self, params) -> ResultadoReporteDTO: ...
    def reporte_incidencias(self, params) -> ResultadoReporteDTO: ...
    def reporte_horarios(self, params) -> ResultadoReporteDTO: ...
    def reporte_matriculas(self, params) -> ResultadoReporteDTO: ...
    def reporte_laboratorios(self, params) -> ResultadoReporteDTO: ...
    def descargar_reporte(self, nombre_archivo: str) -> BinaryIO: ...
```

**Implementación:** `ReporteService` implementa cada método de forma distinta, pero el cliente siempre llama al mismo patrón `servicio.reporte_xxx(params)` sin importar el tipo.

**¿Dónde se aplica?** En `reportes_endpoints.py`, el código es idéntico independientemente del reporte:
```python
return ApiResponse.ok(
    servicio.reporte_equipos(params),
    message="Reporte de equipos generado correctamente.",
)
```
El polimorfismo permite agregar nuevos tipos de reporte simplemente implementando el método en la clase servicio, sin tocar los endpoints.

### Ejemplo concreto de polimorfismo

```python
# En seed.py - diferentes tipos de horarios con comportamiento similar
HORARIOS_EJEMPLO = [
    ("Matutino A", "Dr. Pérez", date(2024, 3, 1), time(8, 0), time(10, 0)),
    ("Matutino B", "Dr. Gómez", date(2024, 3, 15), time(9, 0), time(11, 0)),
    ("Vespertino A", "Dra. Rodríguez", date(2024, 4, 1), time(13, 0), time(15, 0)),
]

# Todos los horarios comparten la misma estructura (mismo "mensaje"),
# pero cada uno tiene características diferentes (distinto docente, fecha, turno).
# El servicio listar_horarios los trata polimórficamente: independientemente
# del nombre_turno o docente_responsable, la operación es la misma.
```

## 3. Herencia

### ¿Qué es?
La herencia permite que una clase derive atributos y métodos de otra clase base, promoviendo la reutilización de código y jerarquías de tipo. En el proyecto se observa en las entidades SQLModel y en la jerarquía de roles/usuarios.

### Aplicación en el proyecto

#### a) Jerarquía de entidades SQLModel
Todas las entidades heredan de `SQLModel`, que a su vez hereda de `BaseModel` de Pydantic. Esto proporciona funcionalidades comunes automáticamente.

**Archivo:** `app/domain/entities/usuario.py`

```python
from sqlmodel import SQLModel, Field, Relationship

class Usuario(SQLModel, table=True):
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
    
    # Relaciones de herencia/composición
    rol: Optional["Rol"] = Relationship(back_populates="usuarios")
    refresh_tokens: list["RefreshToken"] = Relationship(back_populates="usuario")
```

**¿Dónde se aplica?** `SQLModel` provee:
- Serialización/deserialización automática a/from JSON
- Integración con SQLAlchemy ORM
- Campos de auditoría (`creado_en`, `actualizado_en`) en todas las entidades
- Validación de tipos a través de Field descriptors

#### b) Jerarquía de enumerados
Los enumerados usan herencia de `str, Enum` para comportarse tanto como cadena como como enum.

**Archivo:** `app/domain/entities/enums.py` (inferred)

```python
from enum import Enum

class EstadoAlumno(str, Enum):
    ACTIVO = "activo"
    INACTIVO = "inactivo"
    TRASLADADO = "trasladado"

class EstadoEquipo(str, Enum):
    OPERATIVO = "operativo"
    MANTENIMIENTO = "mantenimiento"
    DADOS_DE_BAJA = "dados_de_baja"

class EstadoHorario(str, Enum):
    PROGRAMADO = "programado"
    EN_CURSO = "en_curso"
    FINALIZADO = "finalizado"
    CANCELADO = "cancelado"
```

**¿Dónde se aplica?** Almacenamiento en base de datos como texto varchar, pero con la seguridad tipada de enum en Python:
```python
# Uso en entidad
estado: EstadoHorario = Field(default=EstadoHorario.PROGRAMADO, nullable=False)

# Uso en queries
session.exec(select(Horario).where(Horario.estado == EstadoHorario.EN_CURSO))
```

#### c) Relaciones con herencia (Relationship)
Las entidades usan `Relationship` de SQLModel para establecer herencias de tipo en las consultas.

**Ejemplo en `Laboratorio`:**

```python
class Laboratorio(SQLModel, table=True):
    workstations: List["Workstation"] = Relationship(
        back_populates="laboratorio",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"},
    )
    equipos: List["Equipo"] = Relationship(
        back_populates="laboratorio",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"},
    )
```

**¿Dónde se aplica?** Cuando se elimina un laboratorio, las workstations y equipos asociados se eliminan en cascada gracias a la herencia de comportamientos de SQLAlchemy Relationship.

#### d) Servicio base con herencia
Los servicios implementan interfaces definidas en capas superiores, heredando contratos comunes.

**Archivo:** `app/application/interfaces/reporte_service.py`

```python
from app.application.dtos import ResultadoReporteDTO
from typing import Optional

class AbstractReporteService:
    """Interfaz base para todos los servicios de reporte."""
    
    def reporte_equipos(self, params) -> ResultadoReporteDTO: ...
    def reporte_incidencias(self, params) -> ResultadoReporteDTO: ...
    # ... otros métodos
```

**Implementación concreta:**

```python
class ReporteService(AbstractReporteService):
    def __init__(self, equipo_repo, laboratorio_repo, horario_repo, 
                 alumno_repo, matricula_repo, incidente_repo):
        # Inyección de dependencias - el servicio hereda el contrato
        self.equipo_repo = equipo_repo
        self.laboratorio_repo = laboratorio_repo
        self.horario_repo = horario_repo
        self.alumno_repo = alumno_repo
        self.matricula_repo = matricula_repo
        self.incidente_repo = incidente_repo
    
    def reporte_equipos(self, params) -> ResultadoReporteDTO:
        # Implementación específica para equipos
        ...
    
    def reporte_horarios(self, params) -> ResultadoReporteDTO:
        # Implementación específica para horarios
        ... (usa los repositorios inyectados de manera polimórfica)
```

#### e) Middleware con herencia de comportamiento
El middleware de rate limiting usa condicionales basados en el tipo de petición, heredando el patrón de límite por defecto.

**Archivo:** `app/api/middlewares.py`

```python
class RateLimitMiddleware:
    def __init__(self, app, calls: int = 100, period: int = 60):
        self.app = app
        self.calls = calls  # Límite heredable/ configurables
        self.period = period
```

**¿Dónde se aplica?** 
- Login tiene límite de 5 intentos/minuto
- Rutas generales tienen límite de 100 intentos/minuto
- Cada tipo de endpoint puede tener su propio límite sin repetir la lógica

## 4. Resumen gráfico de aplicación

| Pilar | Archivo/Ejemplo | Aplicación |
|-------|----------------|------------|
| **Abstracción** | `app/domain/repositories/*.py` | Interfaces que ocultan implementación SQL |
| **Polimorfismo** | `app/api/security.py:requiere_roles()` | Mismos decoradores para roles diferentes |
| **Herencia** | `app/domain/entities/*.py` | `SQLModel` base + relaciones `Relationship` |
| **Polimorfismo** | `app/application/interfaces/reporte_service.py` | Mismo patrón de llamada para reportes distintos |
| **Herencia** | `app/application/services/reporte_service_impl.py` | Implementa `AbstractReporteService` |

## Conclusión

Los tres pilares de POO están presentes y bien aplicados en el proyecto Lab Tracker:

1. **Abstracción** permite cambiar implementaciones sin afectar clientes (repositorios interfaces, endpoints que usan contratos).
2. **Polimorfismo** permite tratar objetos de clases diferentes de manera uniforme (roles con `requiere_roles()`, reportes con `AbstractReporteService`).
3. **Herencia** facilita la reutilización y organización del código (entidades de `SQLModel`, enumerados `str, Enum`, relaciones en cascada).

Este diseño hace que el sistema sea mantenible, extensible y que seguir los principios SOLID sea más natural en el desarrollo de nuevas funcionalidades.