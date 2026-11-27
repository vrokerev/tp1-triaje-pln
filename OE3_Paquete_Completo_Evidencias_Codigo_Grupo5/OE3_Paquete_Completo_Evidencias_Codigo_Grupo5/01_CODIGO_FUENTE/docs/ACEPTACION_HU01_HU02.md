# Aceptación individual de HU-01 y HU-02

Fecha: 3 de noviembre de 2026, America/Bogota. Fuente literal: Contexto/HU_TP1_30_Historias_Usuario.docx. Se conserva la redacción original. Las evidencias corresponden al entorno local Docker/Windows y se distinguen de mocks de UI.

**Estado técnico: HU-01 DONE local y HU-02 DONE local; 8/8 CA y 6/6 escenarios verificados. Pendientes dentro de estas dos HU: ninguno observado.** La conformidad del equipo se realiza revisando esta entrega. HU-03 permanece pendiente; tampoco se acepta HU-09 por usar Azurite para la prueba de HU-02.

## HU-01 Estructura inicial del proyecto

Como integrante del equipo de desarrollo, quiero disponer de un repositorio organizado para frontend, backend y documentación, para iniciar el desarrollo de forma mantenible.

| Criterio original | Estado | Evidencia ejecutada |
|---|---|---|
| CA01: El repositorio separa el código de React, FastAPI y la documentación técnica en directorios identificables. | Cumplido local | frontend/src, backend/app, docs y tests separados; test_repository_separation_and_examples. |
| CA02: Existe una guía de instalación local con las dependencias y los comandos de inicio de ambos componentes. | Cumplido local | README incluye requisitos, instalación con lockfiles, inicio/parada Windows y alternativa sin Docker; comandos de ejecución usados en la verificación. |
| CA03: El frontend y el backend pueden iniciarse localmente sin errores de configuración pendientes. | Cumplido local | Uvicorn inició en 127.0.0.1:18080 y Vite en 5173; ambos HTTP 200, build correcto y 2 E2E reales (desktop/móvil). |
| CA04: Las variables sensibles se configuran fuera del código fuente y se entrega solo un archivo de ejemplo sin credenciales reales. | Cumplido local | .env y frontend/.env ignorados; plantillas sin claves; secretos locales aleatorios fuera del índice Git. Pruebas de configuración segura y escaneo del índice. |

### Escenario 1. Inicio de la base técnica

**DADO** dispongo del repositorio y de las dependencias indicadas

**CUANDO** ejecuto los comandos de inicio documentados

**ENTONCES** el frontend y el backend se inician y muestran una respuesta de funcionamiento

**Resultado:** cumplido local. Arranque Uvicorn/Vite más health/ready y E2E reales. La captura muestra la respuesta obtenida del backend.

### Escenario 2. Configuración incompleta

**DADO** falta una variable de entorno obligatoria

**CUANDO** intento iniciar el componente que la necesita

**ENTONCES** el sistema informa el problema de configuración sin mostrar secretos

**Resultado:** cumplido local. test_incomplete_configuration_is_safe y test_invalid_configuration_does_not_echo_credentials; tests/config.test.ts para VITE_API_BASE_URL ausente. Todos rechazan de forma segura sin valores privados.

### Escenario 3. Consulta de estructura

**DADO** abro el repositorio del proyecto

**CUANDO** reviso las carpetas y la guía de instalación

**ENTONCES** identifico por separado frontend, backend y documentación

**Resultado:** cumplido local. test_repository_separation_and_examples más inspección de estructura/README.

## HU-02 Persistencia relacional del sistema

Como integrante del equipo de desarrollo, quiero crear el esquema de datos relacional para usuarios, contenidos, análisis y su trazabilidad, para conservar información consistente durante el flujo de triaje.

| Criterio original | Estado | Evidencia ejecutada |
|---|---|---|
| CA01: El esquema contempla usuarios, contenidos, análisis, indicadores, asignaciones, feedback y auditoría, con claves primarias y foráneas. | Cumplido local | Migración 0001_initial_schema aplicada en PostgreSQL 17.11 real; ocho tablas con PK/FK. test_migration_creates_all_tables_and_foreign_keys y test_commit_and_new_connection_read_related_records. |
| CA02: Las relaciones evitan guardar feedback o asignaciones asociados a análisis inexistentes. | Cumplido local | test_rejects_missing_analysis[feedback/assignment/indicator] comprueba rechazo SQLSTATE 23503, sin reemplazar PostgreSQL por un mock. |
| CA03: Los datos de archivos guardan una referencia al almacenamiento de objetos, no el archivo binario en PostgreSQL. | Cumplido local | test_object_stored_in_azurite_and_only_reference_in_postgresql: PNG real 68 bytes en Azurite, descarga idéntica y metadatos/referencia recuperados tras COMMIT. test_no_binary_columns_and_pending_result_empty verifica ausencia BYTEA. |
| CA04: El esquema puede crearse en un entorno de prueba mediante una migración o script reproducible. | Cumplido local | alembic upgrade head en aplicación y, mediante fixture, en esquema nuevo aleatorio; alembic check sin drift. No se usa create_all como sustituto de migración. |

### Escenario 1. Registro relacionado

**DADO** existe un usuario y un contenido válidos

**CUANDO** creo un análisis asociado y registro sus indicadores

**ENTONCES** la base de datos conserva los registros con relaciones válidas

**Resultado:** cumplido local. test_commit_and_new_connection_read_related_records: usuario/contenido/análisis/indicador guardados, COMMIT, pool descartado y lectura desde conexión nueva.

### Escenario 2. Referencia inexistente

**DADO** intento almacenar un feedback para un análisis inexistente

**CUANDO** ejecuto la operación de inserción

**ENTONCES** la base de datos rechaza la relación inválida

**Resultado:** cumplido local. test_rejects_missing_analysis[feedback]: PostgreSQL rechaza FK con SQLSTATE 23503.

### Escenario 3. Adjunto almacenado

**DADO** un contenido tiene un archivo válido guardado en objetos

**CUANDO** consulto su registro en PostgreSQL

**ENTONCES** encuentro la referencia o metadatos sin el binario completo

**Resultado:** cumplido local. test_object_stored_in_azurite_and_only_reference_in_postgresql: objeto creado y descargado en emulador real; BD conserva URI/metadatos, sin bytes.

## Evidencia y límites

- Backend: 15 tests aprobados en [JUnit](evidencias/backend-tests.xml); registros reales en PostgreSQL y objetos reales en Azurite.
- Frontend: 4 tests aprobados en [JUnit](evidencias/frontend-tests.xml). Tres usan respuestas HTTP de prueba para mensajes; el cuarto ejecuta el build con configuración incompleta. No se usan como prueba aislada de persistencia.
- E2E: 2 pruebas aprobadas en [JUnit](evidencias/e2e-tests.xml), sin interceptar ni simular tráfico.
- Servicios, revisión y estructura de tablas: [verificacion-servicios.json](evidencias/verificacion-servicios.json).
- Compilación TypeScript/Vite y Python, Ruff, pip check y alembic check correctos. npm audit reportó cero vulnerabilidades.
- Contexto: 18 hashes originales conservados. No hubo cambios globales de herramientas ni configuración Windows.

Los datos controlados no son casos periodísticos ni usuarios funcionales; son entradas de pruebas que se escriben y consultan en servicios reales. Los esquemas/contenedores efímeros se limpian al finalizar. La aplicación no muestra métricas ficticias o funciones de HU futuras. Azure cloud, login y archivo subido por usuario final no se implementaron ni se consideran verificados.
