# Guía de patrones implementados

Este documento describe **patrones de diseño** identificados en el backend de Lab Tracker y señala en qué parte del código se aplican.

## 1. Repository

### Qué resuelve
Separa la lógica de negocio del acceso a datos. La capa de aplicación depende de **contratos** (interfaces) y no de una tecnología de persistencia concreta; la implementación real queda en infraestructura.

### Dónde se implementa
- **Contratos (puertos de dominio):** `app/domain/repositories/`
  - Clase base abstracta por entidad, por ejemplo `app/domain/repositories/usuario_repository.py` define `AbstractUsuarioRepository(ABC)` con métodos como `get_by_id`, `get_by_username`, `listar`, `create`, `update`, `delete`.
  - Las abstracciones se exportan desde `app/domain/repositories/__init__.py`.
- **Implementaciones concretas (adaptadores):** `app/infrastructure/repositories/`
  - `app/infrastructure/repositories/base_repository.py` implementa `BaseRepository(Generic[ModelType])` con operaciones CRUD/paginación reutilizables (`get_by_id`, `get_all`, `paginar`, `create`, `update`, `delete`).
  - `app/infrastructure/repositories/usuario_repository_impl.py` implementa `UsuarioRepository(BaseRepository[Usuario], AbstractUsuarioRepository)` y especializa consultas (`get_by_username`, `listar`, etc.).
  - El resto de repositorios (`*_repository_impl.py`) sigue la misma estructura.
- **Consumo desde servicios (capa de aplicación):** `app/application/services/usuario_service_impl.py`
  - `UsuarioService` recibe `AbstractUsuarioRepository` y `AbstractRolRepository` por constructor y opera sobre esos contratos, no sobre SQLModel/Session directamente.
- **Composición en endpoints:** `app/api/endpoints/usuario_endpoints.py`
  - `get_usuario_service` construye el servicio inyectando `UsuarioRepository(session)` y `RolRepository(session)`.

### Nota relacionada
`BaseRepository` también aplica una forma de **Template Method/plantilla reutilizable**: centraliza el flujo común de persistencia y validación (`validar()` antes de guardar) y las subclases concretas agregan consultas específicas.

## 2. Singleton (instancia única de configuración/recursos compartidos)

### Qué resuelve
Garantiza un único punto de configuración y un único recurso compartido de infraestructura, evitando configuraciones inconsistentes y duplicación de conexiones.

### Dónde se implementa
- **Configuración global:** `app/infrastructure/database/config.py`
  - `class Settings(BaseSettings)` define la configuración (BD, JWT, CORS, rate limit, etc.).
  - `settings = Settings()` crea una **única instancia** a nivel de módulo, importada por el resto del sistema.
- **Motor de base de datos único:** `app/infrastructure/database/database.py`
  - `engine = create_engine(settings.DATABASE_URL, **_opciones_engine)` se crea una sola vez al cargar el módulo.
  - `get_session()` abre sesiones sobre ese mismo `engine`; `create_db_and_tables()` también lo reutiliza.
- **Cliente/configuración de Cloudinary:** `app/infrastructure/cloudinary.py`
  - `cloudinary.config(...)` se ejecuta una vez al importar el módulo, dejando una configuración global compartida.
  - Las funciones (`upload_file`, `delete_file`, etc.) operan sobre ese cliente configurado.

### Uso observable
- `main.py` importa `settings` y `create_db_and_tables` para inicializar la app y el esquema.
- Los endpoints/repositorios obtienen sesiones mediante `Depends(get_session)`, apoyándose en el `engine` único.

## Resumen

| Patrón | Propósito | Ubicación principal |
|---|---|---|
| Repository | Abstraer el acceso a datos detrás de interfaces | `app/domain/repositories/`, `app/infrastructure/repositories/`, `app/application/services/` |
| Singleton (módulo/configuración) | Compartir una única instancia de config/recursos | `app/infrastructure/database/config.py`, `app/infrastructure/database/database.py`, `app/infrastructure/cloudinary.py` |

## 3. Strategy (exportación de reportes)

### Qué resuelve
Permite cambiar el algoritmo de salida (Excel/PDF) sin modificar la lógica que arma los datos del reporte. Cada formato encapsula su propia forma de generar el archivo.

### Dónde se implementa
- **Estrategia (contrato):** `app/application/services/report_exporters.py`
  - `ReportExporter` (ABC) define `export(document, output_dir)`.
- **Estrategias concretas:** `app/application/services/report_exporters.py`
  - `ExcelReportExporter`
  - `PdfReportExporter`
  - `obtener_exportador(formato)` selecciona la estrategia según el formato solicitado.
- **Contexto que usa la estrategia:** `app/application/services/reporte_service_impl.py`
  - `ReporteService._generar(...)` construye un `ReportDocument` y delega la exportación al exportador seleccionado.
  - Los métodos `reporte_equipos/incidencias/horarios/matriculas/laboratorios` solo preparan datos/columnas.

### Beneficio
Para agregar un formato nuevo (por ejemplo CSV) solo se crea otra estrategia y se registra en `obtener_exportador`, sin tocar la lógica de negocio de reportes.
