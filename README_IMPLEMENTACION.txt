IMPLEMENTACIÓN COMPLETA - Solicitudes del usuario

FECHA: 2026-12-01

ARCHIVOS CREADOS:
1. usuarios.prueba.txt - Credenciales de usuarios de prueba
2. poo.md - Pilares de POO con ejemplos del proyecto

CAMBIOS PRINCIPALES:

1. POLÍTICA DE LOGIN BLOQUEO
   - 3 intentos fallidos → cuenta bloqueada 30 min
   - Archivo: app/domain/entities/usuario.py
   - Archivo: app/application/services/auth_service_impl.py

2. NUEVOS ENDPOINTS
   - GET /horarios/por-docente/{docente}
   - GET /matriculas/por-docente/{docente}
   - Archivo: app/api/endpoints/horario_endpoints.py
   - Archivo: app/api/endpoints/matricula_endpoints.py

3. ARREGLO DE REPORTES
   - Fecha filter: fecha_desde ahora usa >= en lugar de ==
   - Permisos: reporte_horarios y reporte_matriculas ahora permiten docente
   - Archivo: app/infrastructure/repositories/horario_repository_impl.py (listar_desde)
   - Archivo: app/application/services/reporte_service_impl.py
   - Archivo: app/api/endpoints/reportes_endpoints.py

4. USUARIOS DE PRUEBA SIEMBRADOS
   - docente1 / password123 (rol: docente)
   - gestion1 / gestion123 (rol: gestion_laboratorios)
   - admin / admin123 (ya existía)
   - Archivo: app/infrastructure/database/seed.py

5. DOCUMENTACIÓN POO
   - Arquitectura hexagonal, repositorios como abstracción
   - Polimorfismo: roles con requiere_roles(), reportes polimórficos
   - Herencia: SQLModel base, enumerados str + Enum, relationships
   - Archivo: poo.md

ENDPOINTS EXISTENTES QUE YA FUNCIONAN:
- GET /workstations/laboratorio/{lab_id} - workstations por lab
- GET /equipos/workstation/{workstation_id} - equipos por workstation