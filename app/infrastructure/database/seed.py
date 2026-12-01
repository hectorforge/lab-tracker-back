"""Seed de datos iniciales para desarrollo y pruebas.

Este archivo crea registros idempotentes en todas las tablas del sistema con
datos realistas y consistentes, ajustados a las entidades y esquemas actuales
definidos en ``app.domain.entities``.

Puede ejecutarse durante el lifespan de la app (``main.py``) o manualmente:

    python -c "from app.infrastructure.database.seed import sembrar_datos_base; sembrar_datos_base()"

NOTA: si ya existen registros (se identifican por su código único), se saltan
su creaci├│n, por lo que el seed es seguro de volver a ejecutar.
"""

from datetime import date, time, datetime
from typing import List, Optional

from sqlmodel import Session, select

from app.domain.entities import (
    Alumno,
    AsignacionWorkstation,
    CategoriaTipoEquipo,
    Equipo,
    EstadoAlumno,
    EstadoEquipo,
    EstadoHorario,
    EstadoIncidente,
    EstadoLaboratorio,
    EstadoLicencia,
    EstadoMatricula,
    EstadoTipoEquipo,
    EstadoWorkstation,
    Horario,
    Incidente,
    Laboratorio,
    Licencia,
    Matricula,
    Moneda,
    PrioridadIncidente,
    Rol,
    RolNombre,
    TipoDocumento,
    TipoEquipo,
    TipoLicencia,
    Usuario,
    Workstation,
)
from app.domain.security import hash_password
from app.infrastructure.database.config import settings
from app.infrastructure.database.database import engine
from app.infrastructure.repositories import (
    AlumnoRepository,
    EquipoRepository,
    HorarioRepository,
    IncidenteRepository,
    LaboratorioRepository,
    LicenciaRepository,
    MatriculaRepository,
    RolRepository,
    TipoEquipoRepository,
    UsuarioRepository,
    WorkstationRepository,
)


# ---------------------------------------------------------------------------
# Datos auxiliares
# ---------------------------------------------------------------------------

HOY = date.today()

FECHAS_EQUIPO = [
    date(2024, 1, 15),
    date(2024, 2, 10),
    date(2024, 3, 1),
    date(2024, 4, 5),
    date(2024, 5, 1),
    date(2024, 6, 1),
    date(2024, 7, 1),
    date(2024, 8, 1),
    date(2024, 9, 1),
    date(2024, 10, 15),
]

FECHAS_GARANTIA = [
    date(2026, 1, 15),
    date(2026, 2, 10),
    date(2025, 3, 1),
    date(2027, 1, 20),
    date(2025, 4, 5),
    date(2026, 5, 1),
    date(2028, 7, 1),
    date(2027, 8, 1),
    date(2025, 9, 1),
    date(2027, 10, 15),
]

HORARIOS_EJEMPLO = [
    ("Matutino A", "Dr. Pérez", date(2024, 3, 1), time(8, 0), time(10, 0)),
    ("Matutino B", "Dr. Gómez", date(2024, 3, 15), time(9, 0), time(11, 0)),
    ("Vespertino A", "Dra. Rodríguez", date(2024, 4, 1), time(13, 0), time(15, 0)),
    ("Vespertino B", "Dr. Sánchez", date(2024, 4, 15), time(14, 0), time(16, 0)),
    ("Diurno A", "Dr. Fernández", date(2024, 5, 1), time(8, 30), time(11, 30)),
    ("Matutino C", "Dra. Castillo", date(2024, 5, 15), time(8, 0), time(10, 0)),
    ("Vespertino C", "Ing. Rojas", date(2024, 5, 20), time(14, 0), time(16, 0)),
]

ESTADOS_WS = [
    EstadoWorkstation.DISPONIBLE,
    EstadoWorkstation.CON_FALLA,
    EstadoWorkstation.EN_MANTENIMIENTO,
    EstadoWorkstation.INHABILITADA,
]


# ---------------------------------------------------------------------------
# 1. Roles y usuario admin
# ---------------------------------------------------------------------------

def _crear_roles_y_admin(session: Session) -> Optional[Rol]:
    """Crea los roles por defecto y el usuario administrador si no existen."""
    rol_repo = RolRepository(session)
    usuario_repo = UsuarioRepository(session)

    ROLES_INICIALES = {
        RolNombre.ADMINISTRADOR: "Acceso total a todas las áreas del sistema.",
        RolNombre.GESTION_LABORATORIOS: (
            "Consulta de laboratorios, equipos, alumnos matriculados e incidentes."
        ),
        RolNombre.DOCENTE: (
            "Consulta de horarios, matrículas y asignaciones; puede reportar incidentes."
        ),
    }

    for nombre, descripcion in ROLES_INICIALES.items():
        if not rol_repo.get_by_nombre(nombre):
            rol_repo.create(
                Rol(nombre=nombre.value, descripcion=descripcion, es_activo=True)
            )

    admin_rol = rol_repo.get_by_nombre(RolNombre.ADMINISTRADOR)
    if admin_rol and not usuario_repo.get_by_username(settings.ADMIN_USERNAME):
        usuario_repo.create(
            Usuario(
                username=settings.ADMIN_USERNAME,
                nombres="Administrador",
                apellidos="del Sistema",
                correo="admin@universidad.edu.pe",
                password_hash=hash_password(settings.ADMIN_PASSWORD),
                url_imagen=None,
                activo=True,
                rol_id=admin_rol.id,
            )
        )

    # Usuario docente
    docente_rol = rol_repo.get_by_nombre(RolNombre.DOCENTE)
    if docente_rol and not usuario_repo.get_by_username("docente1"):
        usuario_repo.create(
            Usuario(
                username="docente1",
                nombres="María",
                apellidos="Gómez Pérez",
                correo="maria.gomez@universidad.edu.pe",
                password_hash=hash_password("password123"),
                url_imagen=None,
                activo=True,
                rol_id=docente_rol.id,
            )
        )

    # Usuario de gestión de laboratorios
    gestion_rol = rol_repo.get_by_nombre(RolNombre.GESTION_LABORATORIOS)
    if gestion_rol and not usuario_repo.get_by_username("gestion1"):
        usuario_repo.create(
            Usuario(
                username="gestion1",
                nombres="Personal",
                apellidos="de Laboratorio",
                correo="gestion@universidad.edu.pe",
                password_hash=hash_password("gestion123"),
                url_imagen=None,
                activo=True,
                rol_id=gestion_rol.id,
            )
        )

    return admin_rol


# ---------------------------------------------------------------------------
# 2. Tipos de equipo
# ---------------------------------------------------------------------------

def _crear_tipos_equipo(session: Session) -> List[TipoEquipo]:
    """Crea los tipos de equipo del catálogo institucional."""
    repo = TipoEquipoRepository(session)
    tipos: List[TipoEquipo] = []

    datos_tipos = [
        # (codigo, nombre, descripcion, categoria, especificaciones_minimas,
        #  vida_util_meses, requiere_mantenimiento, requiere_licencia,
        #  costo_referencial, moneda, estado)
        ("TEQ-001", "Computadora de escritorio",
         "PC de escritorio para laboratorio", CategoriaTipoEquipo.HARDWARE,
         "Procesador i7, 16GB RAM, 512GB SSD", 48, True, False, 500.0, Moneda.PEN,
         EstadoTipoEquipo.ACTIVO),
        ("TEQ-002", "Laptop gaming",
         "Laptop de alto rendimiento", CategoriaTipoEquipo.HARDWARE,
         "GPU RTX 3060, 16GB RAM, 1TB SSD", 36, True, False, 800.0, Moneda.PEN,
         EstadoTipoEquipo.ACTIVO),
        ("TEQ-003", "Licencia software académico",
         "Paquete Office 365 y Matlab", CategoriaTipoEquipo.SOFTWARE,
         "Instalación en 20 equipos", None, True, True, 120.0, Moneda.PEN,
         EstadoTipoEquipo.ACTIVO),
        ("TEQ-004", "Impresora láser",
         "Impresora de red A4", CategoriaTipoEquipo.PERIFERICO,
         "Impresión A4 a color duplex", None, True, False, 250.0, Moneda.PEN,
         EstadoTipoEquipo.ACTIVO),
        ("TEQ-005", "Switch de red 24 puertos",
         "Switch capa 2 con PoE+", CategoriaTipoEquipo.REDES,
         "Capa 2, PoE+, 24 puertos", None, True, False, 350.0, Moneda.USD,
         EstadoTipoEquipo.ACTIVO),
        ("TEQ-006", "Proyector interactivo",
         "Proyector 4K con entrada HDMI", CategoriaTipoEquipo.PERIFERICO,
         "Resolución 4K, conexión HDMI", None, True, False, 600.0, Moneda.PEN,
         EstadoTipoEquipo.ACTIVO),
        ("TEQ-007", "Servidor de archivos",
         "Servidor NAS para respaldos", CategoriaTipoEquipo.HARDWARE,
         "RAM 32GB, discos 4TB RAID", None, True, False, 1200.0, Moneda.USD,
         EstadoTipoEquipo.ACTIVO),
        ("TEQ-008", "Silla ergonómica",
         "Silla para puesto de trabajo", CategoriaTipoEquipo.MOBILIARIO,
         "Ajuste lumbar, tela transpirable", None, False, False, 150.0, Moneda.PEN,
         EstadoTipoEquipo.ACTIVO),
        ("TEQ-009", "Licencia de seguridad",
         "Antivirus corporativo", CategoriaTipoEquipo.SEGURIDAD,
         "Antivirus corporativo 3 años", None, True, True, 80.0, Moneda.PEN,
         EstadoTipoEquipo.ACTIVO),
        ("TEQ-010", "Almacenamiento en la nube",
         "1TB por usuario", CategoriaTipoEquipo.ALMACENAMIENTO,
         "1TB por usuario, acceso web", None, True, False, 50.0, Moneda.USD,
         EstadoTipoEquipo.ACTIVO),
    ]

    for dato in datos_tipos:
        (codigo, nombre, descripcion, categoria, especificaciones_minimas,
         vida_util, requiere_mantenimiento, requiere_licencia, costo,
         moneda, estado) = dato

        if not repo.get_by_codigo(codigo):
            repo.create(
                TipoEquipo(
                    codigo=codigo,
                    nombre=nombre,
                    descripcion=descripcion,
                    categoria=categoria,
                    especificaciones_minimas=especificaciones_minimas,
                    vida_util_meses=vida_util,
                    requiere_mantenimiento=requiere_mantenimiento,
                    requiere_licencia=requiere_licencia,
                    costo_referencial=costo,
                    moneda=moneda,
                    estado=estado,
                )
            )

        tipo = repo.get_by_codigo(codigo)
        if tipo:
            tipos.append(tipo)

    return tipos


# ---------------------------------------------------------------------------
# 3. Laboratorios
# ---------------------------------------------------------------------------

def _crear_laboratorios(session: Session) -> List[object]:
    """Crea los laboratorios con sus capacidades."""
    repo = LaboratorioRepository(session)
    labs: List[object] = []

    datos_labs = [
        ("LAB-001", "Laboratorio de Computación", "Bloque A, Nivel 3", 30,
         EstadoLaboratorio.DISPONIBLE),
        ("LAB-002", "Laboratorio de Redes", "Bloque B, Piso 2", 25,
         EstadoLaboratorio.DISPONIBLE),
        ("LAB-003", "Laboratorio de Ingeniería", "Bloque C, Nivel 1", 40,
         EstadoLaboratorio.MANTENIMIENTO),
        ("LAB-004", "Laboratorio de Sistemas", "Bloque A, Nivel 2", 35,
         EstadoLaboratorio.DISPONIBLE),
    ]

    for codigo, nombre, ubicacion, cap, estado in datos_labs:
        if not repo.get_by_codigo(codigo):
            repo.create(
                Laboratorio(                    codigo=codigo,
                    nombre=nombre,
                    ubicacion=ubicacion,
                    capacidad_workstations=cap,
                    estado=estado,
                )
            )

        lab = repo.get_by_codigo(codigo)
        if lab:
            labs.append(lab)

    return labs


# ---------------------------------------------------------------------------
# 4. Workstations
# ---------------------------------------------------------------------------

def _crear_workstations(session: Session, labs: List[object]) -> List[object]:
    """Crea workstations distribuidas entre los laboratorios."""
    repo = WorkstationRepository(session)
    ws: List[object] = []

    distribucion = [
        (labs[0], 5),  # LAB-001: 5 workstations
        (labs[0], 3),  # LAB-001: 3 más
        (labs[1], 4),  # LAB-002: 4 workstations
        (labs[1], 4),  # LAB-002: 4 más
        (labs[2], 6),  # LAB-003: 6 workstations
        (labs[3], 5),  # LAB-004: 5 workstations
        (labs[3], 3),  # LAB-004: 3 más
    ]

    contador = 0
    for lab, cantidad in distribucion:
        for _ in range(cantidad):
            codigo_ws = f"WS-{contador + 1:03d}"
            estado = ESTADOS_WS[contador % len(ESTADOS_WS)]
            contador += 1

            existente = repo.get_by_codigo_y_laboratorio(codigo_ws, lab.id)
            if existente:
                ws.append(existente)
                continue

            repo.create(
                Workstation(                    codigo=codigo_ws,
                    ubicacion_interna=f"{lab.nombre} - Puesto {codigo_ws}",
                    estado=estado,
                    laboratorio_id=lab.id,
                )
            )
            creado = repo.get_by_codigo_y_laboratorio(codigo_ws, lab.id)
            if creado:
                ws.append(creado)

    return ws


# ---------------------------------------------------------------------------
# 5. Equipos
# ---------------------------------------------------------------------------

def _crear_equipos(session: Session, labs: List[object], ws: List[object],
                   tipos: List[TipoEquipo]) -> List[object]:
    """Crea equipos distribuidos entre laboratorios y workstations."""
    repo = EquipoRepository(session)
    equipos: List[object] = []

    datos_equipos = [
        # (lab_idx, ws_idx, codigo_patrimonial, categoria, marca, modelo,
        #  numero_serie, caracteristicas, costo_est, costo_adq, moneda,
        #  fecha_adq_idx, proveedor, garantia_idx, observaciones)
        (0, 0, "EP-2024-001", CategoriaTipoEquipo.HARDWARE, "DELL", "OptiPlex 7050",
         "SN-DELL-001", "Core i5, 8GB RAM, 256GB SSD", 650.0, 600.0, Moneda.PEN,
         0, "Proveedor Tech", 0, "Equipo principal"),
        (0, 1, "EP-2024-002", CategoriaTipoEquipo.HARDWARE, "LENOVO", "ThinkCentre",
         "SN-LENOVO-002", "Core i7, 16GB RAM, 512GB SSD", 800.0, 750.0, Moneda.PEN,
         1, "Proveedor Sistemas", 1, "Laboratorio principal"),
        (0, 2, "EP-2024-003", CategoriaTipoEquipo.PERIFERICO, "HP", "Impresora LaserJet",
         "SN-HP-003", "Impresión A4 a color duplex", 300.0, 280.0, Moneda.PEN,
         2, "Proveedor Ofimática", 2, ""),
        (1, 3, "EP-2024-004", CategoriaTipoEquipo.REDES, "CISCO", "Switch 24 puertos",
         "SN-CISCO-004", "Capa 2, PoE+", 400.0, 380.0, Moneda.USD,
         3, "Proveedor Redes", 3, ""),
        (1, 4, "EP-2024-005", CategoriaTipoEquipo.PERIFERICO, "EPSON", "Proyector",
         "SN-EPSON-005", "Resolución 4K, HDMI", 700.0, 650.0, Moneda.PEN,
         4, "Proveedor Tecnología", 4, "Proyector 1"),
        (2, 5, "EP-2024-006", CategoriaTipoEquipo.HARDWARE, "APPLE", "iMac 27 pulgadas",
         "SN-APPLE-006", "M1 Chip, 8GB RAM, 1TB", 1800.0, 1750.0, Moneda.USD,
         5, "Proveedor Apple", 5, "Estación creativa"),
        (2, 6, "EP-2024-007", CategoriaTipoEquipo.SOFTWARE, "MICROSOFT", "Licencia Office 365",
         "SN-MS-007", "Paquete completo 1 año", 150.0, 120.0, Moneda.PEN,
         6, "Proveedor Microsoft", 6, "Licencia académica"),
        (3, 7, "EP-2024-008", CategoriaTipoEquipo.MOBILIARIO, "ERGONOMIC", "Silla ergonómica",
         "SN-ERGO-008", "Ajuste lumbar, tela transpirable", 200.0, 180.0, Moneda.PEN,
         7, "Proveedor Muebles", 7, "Sillas de oficina"),
        (3, 8, "EP-2024-009", CategoriaTipoEquipo.SEGURIDAD, "KASPERSKY", "Antivirus corporativo",
         "SN-KASP-009", "Licencia 3 años", 100.0, 90.0, Moneda.PEN,
         8, "Proveedor Seguridad", 8, ""),
        (0, 9, "EP-2024-010", CategoriaTipoEquipo.ALMACENAMIENTO, "SEAGATE", "Disco externo 4TB",
         "SN-SEAG-010", "Almacenamiento backup", 350.0, 330.0, Moneda.USD,
         9, "Proveedor Almacenamiento", 9, ""),
        (1, 0, "EP-2024-011", CategoriaTipoEquipo.HARDWARE, "LENOVO", "ThinkStation P620",
         "SN-LENOVO-011", "Workstation potente, 64GB RAM", 3200.0, 3100.0, Moneda.USD,
         0, "Proveedor Tech", 0, "Estación de render"),
        (2, 1, "EP-2024-012", CategoriaTipoEquipo.PERIFERICO, "HP", "Impresora LaserJet Pro",
         "SN-HP-012", "Velocidad 40 ppm", 380.0, 350.0, Moneda.PEN,
         1, "Proveedor Ofimática", 1, "Reposición"),
        (3, 2, "EP-2024-013", CategoriaTipoEquipo.REDES, "TP-LINK", "Router Gigabit",
         "SN-TPL-013", "4 puertos Gigabit, firewall", 250.0, 230.0, Moneda.USD,
         2, "Proveedor Redes", 2, ""),
        (0, 3, "EP-2024-014", CategoriaTipoEquipo.HARDWARE, "DELL", "Latitud 5420",
         "SN-DELL-014", "Notebook, 14 pulgadas, i7", 1500.0, 1450.0, Moneda.USD,
         3, "Proveedor Tech", 3, "Portátil docente"),
        (1, 4, "EP-2024-015", CategoriaTipoEquipo.SEGURIDAD, "MALWAREBYTES", "Anti-malware corporativo",
         "SN-MB-015", "Licencia 5 estaciones", 120.0, 110.0, Moneda.PEN,
         4, "Proveedor Seguridad", 4, ""),
    ]

    for i, (lab_idx, ws_idx, cod_pat, categoria, marca, modelo, num_ser,
             caracteristicas, costo_est, costo_adq, moneda, fecha_adq_idx,
             proveedor, garantia_idx, observaciones) in enumerate(datos_equipos):

        lab = labs[lab_idx]
        ws_obj = ws[ws_idx] if ws_idx < len(ws) else None
        tipo_eq = tipos[i % len(tipos)] if tipos else None

        fecha_ref = FECHAS_EQUIPO[fecha_adq_idx] if fecha_adq_idx < len(FECHAS_EQUIPO) else HOY
        garantia = FECHAS_GARANTIA[garantia_idx] if garantia_idx < len(FECHAS_GARANTIA) else HOY

        eq_data = {
            "codigo_patrimonial": cod_pat,
            "categoria": categoria,
            "marca": marca,
            "modelo": modelo,
            "numero_serie": num_ser,
            "caracteristicas": caracteristicas,
            "estado": EstadoEquipo.OPERATIVO,
            "laboratorio_id": lab.id,
            "workstation_id": ws_obj.id if ws_obj else None,
            "tipo_equipo_id": tipo_eq.id if tipo_eq else None,
            "costo_estimado": costo_est,
            "costo_adquisicion": costo_adq,
            "moneda": moneda,
            "fecha_adquisicion": fecha_ref,
            "proveedor": proveedor,
            "garantia_hasta": garantia,
            "observaciones": observaciones or None,
            "url_imagen": None,
        }

        existing = repo.get_by_codigo_patrimonial(cod_pat)
        if not existing:
            repo.create(Equipo(**eq_data))
        creado = repo.get_by_codigo_patrimonial(cod_pat)
        if creado and creado not in equipos:
            equipos.append(creado)

    return equipos


# ---------------------------------------------------------------------------
# 6. Horarios
# ---------------------------------------------------------------------------

def _crear_horarios(session: Session, labs: List[object]) -> List[object]:
    """Crea horarios para los laboratorios."""
    repo = HorarioRepository(session)
    horarios: List[object] = []

    for idx, (nombre_turno, docente, fecha, hi, hf) in enumerate(HORARIOS_EJEMPLO):
        lab = labs[idx % len(labs)]

        existente = session.exec(
            select(Horario).where(                Horario.laboratorio_id == lab.id,
                Horario.nombre_turno == nombre_turno,
                Horario.fecha == fecha,
            )
        ).first()
        if existente:
            horarios.append(existente)
            continue

        repo.create(
            Horario(                laboratorio_id=lab.id,
                nombre_turno=nombre_turno,
                docente_responsable=docente,
                fecha=fecha,
                hora_inicio=hi,
                hora_fin=hf,
                estado=EstadoHorario.PROGRAMADO,
            )
        )
        creado = session.exec(
            select(Horario).where(                Horario.laboratorio_id == lab.id,
                Horario.nombre_turno == nombre_turno,
                Horario.fecha == fecha,
            )
        ).first()
        if creado:
            horarios.append(creado)

    return horarios


# ---------------------------------------------------------------------------
# 7. Alumnos
# ---------------------------------------------------------------------------

def _crear_alumnos(session: Session) -> List[object]:
    """Crea alumnos de ejemplo."""
    repo = AlumnoRepository(session)
    alumnos: List[object] = []

    datos_alumnos = [
        # (codigo, nombres, apellidos, tipo_documento, numero_documento,
        #  correo_institucional, carrera, semestre, grupo)
        ("ALU-2024001", "Ana", "García Pérez", TipoDocumento.DNI, "76543210A",
         "ana.garcia@universidad.edu.pe", "Ingeniería de Sistemas", 3, "A"),
        ("ALU-2024002", "Luis", "Fernández Díaz", TipoDocumento.DNI, "87654321B",
         "luis.fernandez@universidad.edu.pe", "Ingeniería de Sistemas", 4, "B"),
        ("ALU-2024003", "María", "López Torres", TipoDocumento.DNI, "98765432C",
         "maria.lopez@universidad.edu.pe", "Redes y Comunicaciones", 2, "A"),
        ("ALU-2024004", "Carlos", "Ramírez Muñoz", TipoDocumento.DNI, "12345678D",
         "carlos.ramirez@universidad.edu.pe", "Ingeniería de Software", 5, "C"),
        ("ALU-2024005", "Lucía", "Torres Vega", TipoDocumento.DNI, "23456789E",
         "lucia.torres@universidad.edu.pe", "Ingeniería de Sistemas", 3, "A"),
        ("ALU-2024006", "Jorge", "Díaz Rivas", TipoDocumento.DNI, "34567890F",
         "jorge.diaz@universidad.edu.pe", "Redes y Comunicaciones", 4, "B"),
        ("ALU-2024007", "Sofía", "Vargas León", TipoDocumento.DNI, "45678901G",
         "sofia.vargas@universidad.edu.pe", "Ingeniería de Software", 2, "A"),
        ("ALU-2024008", "Pedro", "Castillo Mora", TipoDocumento.DNI, "56789012H",
         "pedro.castillo@universidad.edu.pe", "Ingeniería de Sistemas", 3, "C"),
        ("ALU-2024009", "Elena", "Ruiz Flores", TipoDocumento.DNI, "67890123I",
         "elena.ruiz@universidad.edu.pe", "Redes y Comunicaciones", 4, "B"),
        ("ALU-2024010", "Miguel", "Núñez Salas", TipoDocumento.DNI, "78901234J",
         "miguel.nunez@universidad.edu.pe", "Ingeniería de Software", 2, "A"),
    ]

    for (codigo, nombres, apellidos, tipo_documento, numero_documento,
         correo_institucional, carrera, semestre, grupo) in datos_alumnos:

        if not repo.get_by_codigo(codigo):
            repo.create(
                Alumno(                    codigo=codigo,
                    nombres=nombres,
                    apellidos=apellidos,
                    tipo_documento=tipo_documento,
                    numero_documento=numero_documento,
                    correo_institucional=correo_institucional,
                    correo_personal=None,
                    telefono=None,
                    fecha_nacimiento=None,
                    carrera=carrera,
                    semestre=semestre,
                    grupo=grupo,
                    estado=EstadoAlumno.ACTIVO,
                    fecha_ingreso=HOY,
                    observaciones=None,
                )
            )

        alumno = repo.get_by_codigo(codigo)
        if alumno:
            alumnos.append(alumno)

    return alumnos


# ---------------------------------------------------------------------------
# 8. Matrículas
# ---------------------------------------------------------------------------

def _crear_matriculas(session: Session, alumnos: List[object],
                      horarios: List[object]) -> List[object]:
    """Matricula alumnos en horarios de laboratorio."""
    repo = MatriculaRepository(session)
    matriculas: List[object] = []

    # (alumno_idx, horario_idx, estado, observaciones)
    datos_matriculas = [
        (0, 0, EstadoMatricula.MATRICULADO, "Matrícula regular"),
        (1, 0, EstadoMatricula.MATRICULADO, "Matrícula regular"),
        (2, 1, EstadoMatricula.MATRICULADO, "Matrícula regular"),
        (3, 2, EstadoMatricula.MATRICULADO, "Matrícula regular"),
        (4, 3, EstadoMatricula.MATRICULADO, "Matrícula regular"),
        (5, 4, EstadoMatricula.MATRICULADO, "Matrícula regular"),
        (6, 5, EstadoMatricula.MATRICULADO, "Matrícula regular"),
        (7, 6, EstadoMatricula.MATRICULADO, "Matrícula regular"),
        (8, 0, EstadoMatricula.RETIRADO, "Retirado por motivos personales"),
        (9, 1, EstadoMatricula.COMPLETADO, "Curso completado"),
    ]

    for alumno_idx, horario_idx, estado, observaciones in datos_matriculas:
        alumno = alumnos[alumno_idx]
        horario = horarios[horario_idx]

        existente = repo.get_por_alumno_y_horario(alumno.id, horario.id)
        if existente:
            matriculas.append(existente)
            continue

        repo.create(
            Matricula(                alumno_id=alumno.id,
                horario_id=horario.id,
                estado=estado,
                observaciones=observaciones,
            )
        )
        creado = repo.get_por_alumno_y_horario(alumno.id, horario.id)
        if creado:
            matriculas.append(creado)

    return matriculas


# ---------------------------------------------------------------------------
# 9. Asignaciones workstation
# ---------------------------------------------------------------------------

def _crear_asignaciones_workstation(session: Session, horarios: List[object],
                                    ws: List[object], alumnos: List[object]) -> List[object]:
    """Asigna workstations a alumnos dentro de cada horario."""
    repo = HorarioRepository(session)
    asignaciones: List[object] = []

    # Para cada horario, asignamos las primeras workstations disponibles a los
    # alumnos matriculados en ese horario.
    plan = [
        # (horario_idx, [(ws_idx, alumno_idx), ...])
        (0, [(0, 0), (1, 1)]),
        (1, [(2, 2)]),
        (2, [(3, 3)]),
        (3, [(4, 4)]),
        (4, [(5, 5)]),
        (5, [(6, 6)]),
        (6, [(7, 7)]),
    ]

    for horario_idx, pares in plan:
        horario = horarios[horario_idx]
        for ws_idx, alumno_idx in pares:
            if ws_idx >= len(ws) or alumno_idx >= len(alumnos):
                continue
            workstation = ws[ws_idx]
            alumno = alumnos[alumno_idx]

            existente = repo.get_asignacion_por_horario_y_workstation(
                horario.id, workstation.id
            )
            if existente:
                asignaciones.append(existente)
                continue

            repo.create_asignacion(
                AsignacionWorkstation(                    horario_id=horario.id,
                    workstation_id=workstation.id,
                    codigo_alumno=alumno.codigo,
                    alumno_id=alumno.id,
                    observaciones="Asignación inicial",
                )
            )
            creado = repo.get_asignacion_por_horario_y_workstation(
                horario.id, workstation.id
            )
            if creado:
                asignaciones.append(creado)

    return asignaciones


# ---------------------------------------------------------------------------
# 10. Incidentes
# ---------------------------------------------------------------------------

def _crear_incidentes(session: Session, equipos: List[object]) -> List[object]:
    """Crea incidentes asociados a equipos."""
    repo = IncidenteRepository(session)
    incidentes: List[object] = []

    datos_incidentes = [
        # (equipo_idx, prioridad, reportado_por, descripcion, estado)
        (0, PrioridadIncidente.ALTA, "Dr. Pérez",
         "Sobrecalentamiento del procesador", EstadoIncidente.EN_PROCESO),
        (2, PrioridadIncidente.MEDIA, "Ing. Torres",
         "Impresora no responde a la red", EstadoIncidente.EN_PROCESO),
        (5, PrioridadIncidente.BAJA, "Asistente de laboratorio",
         "Tecla suelta en teclado", EstadoIncidente.PENDIENTE),
        (8, PrioridadIncidente.ALTA, "Ing. Torres",
         "Fallos en la fuente de poder", EstadoIncidente.EN_PROCESO),
        (11, PrioridadIncidente.MEDIA, "Dr. Gómez",
         "Actualización de software pendiente", EstadoIncidente.PENDIENTE),
    ]

    for equipo_idx, prioridad, reportado_por, descripcion, estado in datos_incidentes:
        equipo = equipos[equipo_idx]

        inc = Incidente(            equipo_id=equipo.id,
            reportado_por=reportado_por,
            descripcion=descripcion,
            prioridad=prioridad,
            estado=estado,
        )
        repo.create(inc)
        incidentes.append(inc)

    return incidentes


# ---------------------------------------------------------------------------
# 11. Licencias
# ---------------------------------------------------------------------------

def _crear_licencias(session: Session, tipos: List[TipoEquipo],
                     equipos: List[object]) -> List[object]:
    """Crea licencias asociadas a tipos de equipo y equipos."""
    repo = LicenciaRepository(session)
    licencias: List[object] = []

    datos_licencias = [
        # (codigo, nombre, tipo, tipo_equipo_idx, equipo_idx, fecha_adq,
        #  fecha_venc, costo, moneda, estado, observaciones)
        ("LIC-2024-001", "Office 365 Académico", TipoLicencia.SUSCRIPCION, 2, None,
         date(2024, 3, 1), date(2027, 3, 1), 120.0, Moneda.PEN,
         EstadoLicencia.ACTIVA, "Renovación anual"),
        ("LIC-2024-002", "Antivirus Corporativo", TipoLicencia.PERPETUA, 8, None,
         date(2023, 1, 1), None, 80.0, Moneda.PEN,
         EstadoLicencia.ACTIVA, "Licencia perpetua"),
        ("LIC-2024-003", "Windows 11 Educación", TipoLicencia.SUSCRIPCION, 0, 0,
         date(2024, 1, 15), date(2027, 1, 15), 150.0, Moneda.PEN,
         EstadoLicencia.ACTIVA, "Asignada a equipo EP-2024-001"),
    ]

    for (codigo, nombre, tipo, tipo_equipo_idx, equipo_idx, fecha_adq,
         fecha_venc, costo, moneda, estado, observaciones) in datos_licencias:

        if not repo.get_by_codigo(codigo):
            tipo_equipo = tipos[tipo_equipo_idx] if tipo_equipo_idx < len(tipos) else None
            equipo = equipos[equipo_idx] if equipo_idx is not None and equipo_idx < len(equipos) else None

            repo.create(
                Licencia(                    codigo=codigo,
                    nombre=nombre,
                    tipo=tipo,
                    clave_producto=None,
                    fabricante=None,
                    cantidad_usuarios=1,
                    fecha_adquisicion=fecha_adq,
                    fecha_vencimiento=fecha_venc,
                    costo=costo,
                    moneda=moneda,
                    estado=estado,
                    equipo_id=equipo.id if equipo else None,
                    tipo_equipo_id=tipo_equipo.id if tipo_equipo else None,
                    observaciones=observaciones,
                )
            )

        lic = repo.get_by_codigo(codigo)
        if lic:
            licencias.append(lic)

    return licencias


# ---------------------------------------------------------------------------
# Función principal
# ---------------------------------------------------------------------------

def sembrar_datos_base() -> None:
    """Crea todos los datos iniciales para desarrollo.

    Orden de creaci├│n (respeta claves for├Īneas):
    1. Roles y usuario administrador
    2. Tipos de equipo
    3. Laboratorios
    4. Workstations
    5. Equipos
    6. Horarios
    7. Alumnos
    8. Matrículas
    9. Asignaciones workstation
    10. Incidentes
    11. Licencias

    Si ya existen registros, se saltan la creaci├│n (idempotente).
    """
    with Session(engine) as session:
        print("🌱 Iniciando seed de datos...")

        # 1. Roles y admin
        print("  - Creando roles y administrador...")
        _crear_roles_y_admin(session)

        # 2. Tipos de equipo
        print("  - Creando tipos de equipo...")
        tipos = _crear_tipos_equipo(session)

        # 3. Laboratorios
        print("  - Creando laboratorios...")
        labs = _crear_laboratorios(session)

        # 4. Workstations
        print("  - Creando workstations...")
        ws = _crear_workstations(session, labs)

        # 5. Equipos
        print("  - Creando equipos...")
        equipos = _crear_equipos(session, labs, ws, tipos)

        # 6. Horarios
        print("  - Creando horarios...")
        horarios = _crear_horarios(session, labs)

        # 7. Alumnos
        print("  - Creando alumnos...")
        alumnos = _crear_alumnos(session)

        # 8. Matrículas
        print("  - Creando matrículas...")
        matriculas = _crear_matriculas(session, alumnos, horarios)

        # 9. Asignaciones workstation
        print("  - Creando asignaciones workstation...")
        asignaciones = _crear_asignaciones_workstation(session, horarios, ws, alumnos)

        # 10. Incidentes
        print("  - Creando incidentes...")
        incidentes = _crear_incidentes(session, equipos)

        # 11. Licencias
        print("  - Creando licencias...")
        licencias = _crear_licencias(session, tipos, equipos)

    # Resumen (fuera del bloque with para usar listas ya en memoria)
    print("\n✅ Seed completado exitosamente!")
    print(f"   - Roles/Usuario: Verificados")
    print(f"   - Tipos de equipo: {len(tipos)} creados/verificados")
    print(f"   - Laboratorios: {len(labs)} creados/verificados")
    print(f"   - Workstations: {len(ws)} creadas/verificadas")
    print(f"   - Equipos: {len(equipos)} creados/verificados")
    print(f"   - Horarios: {len(horarios)} creados/verificados")
    print(f"   - Alumnos: {len(alumnos)} creados/verificados")
    print(f"   - Matrículas: {len(matriculas)} creadas/verificadas")
    print(f"   - Asignaciones WS: {len(asignaciones)} creadas/verificadas")
    print(f"   - Incidentes: {len(incidentes)} creados/verificados")
    print(f"   - Licencias: {len(licencias)} creadas/verificadas")
