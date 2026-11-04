# Entrega HU-11 · Identificación única de análisis

HU-11 **COMPLETADA**: cuatro criterios originales satisfechos. Se conserva el alcance previo: HU-06 PARCIAL y HU-09 PARCIAL por Azure Blob Storage cloud. No se implementa HU-12. Base verificada antes de cambios: commit `b214d81`, 456 pruebas aprobadas. Esta entrega añade identidad formal persistente a las tres modalidades sin reemplazar claves ni registros anteriores.

## Fuente original y matriz de aceptación

Fuente: `Contexto/HU_TP1_30_Historias_Usuario.docx`, leído íntegramente para HU-11, sin modificarlo. Nombre exacto: **Identificación única de análisis**. Sprint 2, prioridad Alta, 3 SP; vistas/artefactos Bandeja / Resultado / Historial. Descripción original:

> Como integrante del equipo de desarrollo, quiero asignar a cada análisis un código único y fecha/hora de registro, para identificar y rastrear los casos sin ambigüedad.

El rol de la historia es integrante del equipo de desarrollo; el usuario operativo autorizado para crear y consultar sus casos es Verificador. Se revisaron además Memoria/Capstone, RF05, modelo lógico/físico, Content/Analysis, arquitectura y flujos HU-07 a HU-10. La matriz previa a implementación está en [PLAN_HU11.md](PLAN_HU11.md).

| Criterio original | Implementación | Prueba y evidencia | Resultado |
|---|---|---|---|
| CA01 Cada análisis recibe un identificador único generado por el backend. | Default PostgreSQL basado en secuencia; `formal_code` NOT NULL, UNIQUE y CHECK; entrada cliente rechazada | Creación de seis variantes, concurrencia real entre conexiones/verificadores, restricciones SQL y navegador | Cumplido |
| CA02 La fecha y hora de creación se registran de forma automática. | `Analysis.created_at` TIMESTAMPTZ existente, default `now()` PostgreSQL; API UTC, UI America/Lima | Nueva conexión tras COMMIT, reloj DB, distinción de fecha Content y prueba de cambio de día UTC/Perú | Cumplido |
| CA03 El identificador y la fecha se muestran en el detalle y pueden recuperarse desde la bandeja o historial. | Confirmación, detalle, procesamiento pendiente y consulta individual exacta desde Bandeja → detalle | Chromium: consulta, navegación y recarga en cinco anchos; API privada por propietario | Cumplido desde Bandeja |
| CA04 Un reintento sobre un análisis existente mantiene su mismo identificador. | Reutiliza análisis por idempotencia; lectura de identidad almacenada; trigger de inmutabilidad | Replay secuencial/concurrente, rollback SQL, conflicto de contexto, misma fecha/código y objeto intacto | Cumplido |

Gherkin original y cobertura:

| Escenario | DADO | CUANDO | ENTONCES | Cobertura |
|---|---|---|---|---|
| 1. Creación de análisis | se ha registrado un contenido válido | creo una solicitud de análisis | el sistema asigna un código único y registra su fecha/hora | API real TEXT, URL manual/automática, PDF/DOCX/JPG/PNG; confirmaciones Chromium |
| 2. Dos análisis distintos | existen dos contenidos registrados | genero un análisis para cada contenido | ambos análisis tienen códigos diferentes | Dos registros y ocho solicitudes concurrentes entre dos verificadores; dos textos por ancho en Chromium |
| 3. Reintento | un análisis existente requiere reintento | ejecuto el reintento permitido | el análisis conserva su código original | Reenvío permitido con la misma clave y carga, en tres modalidades; no ejecuta reintento de PLN |

No hay criterios originales pendientes de HU-11. CA03 se satisface mediante recuperación desde Bandeja; no exige implementar simultáneamente Historial. Se añadió solo consulta exacta de un caso propio, sin listados, filtros ni búsqueda avanzada de HU-19/20.

## Identidad, tiempo y migración

El backlog no fija un formato. Se adopta `AN-` seguido de **12 dígitos**, por ejemplo `AN-000000000012`. La secuencia global del esquema `analysis_formal_number_seq` es BIGINT, mínimo 1, máximo 999999999999, NO CYCLE y CACHE 1. No reinicia por año. El default en PostgreSQL produce la cadena dentro de la transacción que crea Analysis; UNIQUE evita duplicación y CHECK valida formato. No hay MAX+1, contador de proceso ni código generado por React. Los límites evitan truncamiento de `lpad`; agotar capacidad provoca error en vez de reutilizar un código.

Los rollbacks y carreras pueden consumir valores de secuencia: los saltos son normales y no representan casos perdidos. La operación de registro sigue siendo atómica Content + Analysis; un fallo SQL revierte ambos. Las garantías de idempotencia y los bloqueos transaccionales existentes se reutilizan. Repetir una solicitud compatible devuelve exactamente código, fecha y UUID originales. Una clave incompatible produce 409, incluso si cambia contexto.

Se mantienen tres conceptos distintos:

| Campo | Responsabilidad |
|---|---|
| Content.id / Analysis.id UUID | Claves primarias, relaciones y rutas existentes |
| Analysis.code (`internal/<uuid>`) | Código técnico anterior, conservado para compatibilidad |
| Analysis.formal_code | Identidad formal visible, única y persistente de HU-11 |

La fecha HU-11 es **creación de Analysis**, no registro de Content ni inicio/final del procesamiento. Se reutiliza `Analysis.created_at` con zona horaria y default PostgreSQL `now()` (tiempo de inicio de transacción). La base local usa Etc/UTC; la API normaliza a UTC y React presenta fecha/hora en America/Lima, incluyendo segundos y etiqueta hora de Perú. La fecha de Content se muestra por separado. No se asignan fechas de inicio/final de PLN: los casos siguen PENDING. Un trigger bloquea cambios posteriores de código formal o creación, incluso por SQL directo.

Migración **0005_analysis_identity**, dependiente de 0004_file_metadata:

1. Añade `formal_code` y la secuencia sin reemplazar columnas.
2. Asigna códigos a históricos por orden total estable `created_at, id`; conserva sus fechas.
3. Posiciona la secuencia después de los existentes, instala default, restricciones y trigger.
4. Las ejecuciones posteriores de `upgrade head` no vuelven a asignar códigos.

Se aplicó contra PostgreSQL real. Había **11 análisis históricos**; ahora tienen códigos AN-000000000001 a AN-000000000011. Se compararon hashes de todas las columnas originales de cada fila anterior, incluyendo usuarios, relaciones, contenido, contexto, código técnico, fechas y referencias Blob. Los siete objetos originales se recuperaron realmente desde Azurite y se verificó su SHA-256. Las cuatro credenciales privadas se conservaron byte por byte; no se cambiaron roles, estados ni supervisiones.

La prueba automatizada de migración crea además un esquema histórico en revisión 0004 con fechas diferentes/empatadas y verifica orden determinista, todos los valores anteriores, segunda ejecución y siguiente código. Las firmas locales anteriores a la migración se guardan solo en `.local`, fuera de Git. No se reconstruye una línea base para afirmar conservación. El downgrade se detiene explícitamente: eliminar identidades persistidas necesita un plan autorizado de conservación/respaldo. Antes de aplicar esta migración con tráfico en otro entorno, detener escrituras y disponer de respaldo PostgreSQL.

## API, autorización y frontend

| Endpoint | Cambio |
|---|---|
| POST /api/v1/contents/text | Añade analysis_code y analysis_created_at a la respuesta; conserva replayed |
| POST /api/v1/contents/url | Mismos campos, sin alterar SSRF/DNS/TLS, procedencia ni extracción |
| POST /api/v1/contents/file | Mismos campos; conserva archivo, SHA-256, extracción y contexto |
| GET /api/v1/contents/{content_id} | Recupera código y fecha persistidos, incluido contenido histórico |
| GET /api/v1/analyses/by-code/{code} | Consulta exacta privada mínima desde Bandeja |

La consulta por código devuelve solo content_id, analysis_id, analysis_code, analysis_created_at, analysis_status y content_type. Exige sesión y rol VERIFIER; comprueba simultáneamente Content.created_by y Analysis.requested_by. Sin sesión responde 401, otros roles 403. Código mal formado, inexistente o ajeno produce el mismo 404 «Análisis no disponible». No ofrece pistas de existencia, contenido ni contexto de terceros. La política existente aplica Cache-Control no-store a las respuestas API. Conocer un número secuencial no concede acceso.

Los cuerpos JSON rechazan campos adicionales. El multipart de archivo admite exclusivamente file, idempotency_key y context_json; el cliente no puede enviar código ni fechas. Las credenciales y cookies no se imprimen en logs/informes. Se reutilizan sesiones HttpOnly y protección de origen existentes.

| Archivo / grupo | Responsabilidad |
|---|---|
| backend/migrations/versions/0005_analysis_identity.py | Backfill, secuencia, restricciones y trigger |
| backend/app/models.py | Modelo y default formal_code |
| backend/app/contents/schemas.py, service.py | Contrato compartido y lectura de código/fecha DB |
| backend/app/contents/identity_router.py, main.py | Consulta privada y registro de router |
| backend/app/contents/file_router.py | Rechazo de identidad elegida por multipart |
| frontend/src/AnalysisIdentity.tsx | Presentación compartida, fecha Perú y semántica time |
| frontend/src/AnalysisLookup.tsx, content-api.ts | Consulta exacta, errores y enlace privado al detalle |
| TextRegistration.tsx, UrlRegistration.tsx, FileRegistration.tsx, ContentDetail.tsx | Integración de identidad en flujos existentes |
| auth.tsx, ui/PendingView.tsx, ui/ui.css | Consulta en Bandeja y adaptación responsive |
| backend/tests/test_analysis_identity.py | 30 pruebas HU-11 con PostgreSQL real |
| frontend/tests/AnalysisIdentity.test.tsx | 17 pruebas unitarias nuevas, dobles HTTP identificados |
| tests/e2e/analysis-identity.spec.ts y tests/playwright.identity.config.ts | 15 recorridos Chromium reales |
| scripts/run-auth-e2e.py | Modo --identity, aislamiento y limpieza de recursos propios |
| scripts/verify-hu11-*.py | Preparación demo idempotente, migración, preservación y consolidación |
| scripts/verify-foundation.py, backend/tests/test_persistence.py | Revisión vigente 0005 |
| docs/PLAN_HU11.md, este informe, README y matriz HU-06 | Trazabilidad, operación y alcance |

## Resultados y evidencias

| Batería final | Aprobadas | Fallos / omitidas |
|---|---:|---:|
| Backend completo | 321 (incluye 30 HU-11) | 0 / 0 |
| Frontend completo | 91 (incluye 17 HU-11) | 0 / 0 |
| Chromium completo | 106 (91 previas + 15 HU-11) | 0 / 0 |
| Total | **518** | **0 / 0** |

Los XML se conservan en `docs/evidencias`: backend-tests.xml, frontend-tests.xml y reportes e2e-tests.xml/hu03..hu11-e2e-tests.xml. `hu11-backend-tests.xml` extrae los 30 casos del informe completo sin sumarlos dos veces. `hu11-verificacion.json` consolida conteos y SHA-256. Las evidencias previas que se regeneraron se conservan desde el commit base en `docs/evidencias/baseline-hu10`.

Se verifican seis fuentes/formats, generación automática, concurrencia con claves iguales/diferentes y dos verificadores, persistencia tras COMMIT/nueva conexión, rollback SQL real con salto permitido, identidad SQL inmutable, contexto incompatible, restricciones y entradas cliente, propietario/roles y migración histórica. Las unitarias React prueban cambio de día UTC/Perú, formularios, detalles, lookup y errores mediante dobles HTTP explícitos; no acreditan persistencia. Las integrales utilizan PostgreSQL y Azurite reales aislados, parsers/OCR y servidor HTTPS controlado para enlaces; no llaman IA ni Azure cloud.

Los 15 escenarios HU-11 repiten Texto/Enlace/Archivo en **360, 390, 768, 1280 y 1440 px**; comprueban código/fecha, replay, detalle, recarga, PENDING, privacidad, errores y ausencia de desbordamiento. Se conservan 12 capturas: confirmación Texto/Enlace/Archivo, detalle Texto/Archivo y consulta desde Bandeja, cada una en 390/1280. Se inspeccionaron visualmente móvil y escritorio.

Ejemplos visuales: [consulta desde Bandeja en móvil](evidencias/hu11-consulta-bandeja-390.png), [detalle de archivo en escritorio](evidencias/hu11-detalle-archivo-1280.png), [confirmación de texto](evidencias/hu11-confirmacion-texto-390.png) y [confirmación de enlace](evidencias/hu11-confirmacion-enlace-1280.png).

Ejemplos de la base principal, preparados mediante la API e identificados como ficticios:

| Caso | Código | Fecha UTC almacenada |
|---|---|---|
| Primer texto HU-11 | AN-000000000012 | 2026-11-04T19:09:08.806719Z |
| Segundo texto HU-11 | AN-000000000013 | 2026-11-04T19:09:08.857872Z |
| Enlace manual HU-11 | AN-000000000014 | 2026-11-04T19:09:08.896709Z |
| PDF HU-11 | AN-000000000015 | 2026-11-04T19:09:08.935173Z |

`hu11-demo-verification.json` guarda UUID, URL de detalle y comparación de identidad al reenviar, sin texto ni secretos. Los cinco casos HU-10 siguen consultables con códigos 7 a 11 y sus fechas originales. `hu11-migration-verification.json` acredita los 11 históricos y siete objetos. `hu11-preservation-verification.json` registra la comparación de columnas originales/cuentas/relaciones mediante `verify-hu11-preservation.py`; el diagnóstico acredita 18 documentos Contexto intactos.

Verificaciones adicionales: Alembic upgrade/check sin operaciones pendientes; Ruff y compilación Python correctos; TypeScript/Vite sin errores; API /health/ready y frontend HTTP 200; cuatro cuentas con autenticación/roles/logout HTTP y navegador; escaneo de candidatos Git frente a secretos privados conocidos. Dos avisos de deprecación de dependencias de pruebas (Starlette/httpx y pypdf add_js en fixture de archivo activo) no impiden la batería. No se afirma una auditoría exhaustiva de seguridad.

## Operación en Windows y reproducción

Usar los procesos activos; no abrir duplicados. PowerShell desde el proyecto:

```powershell
Set-Location 'C:\Users\PC\Desktop\TESIS APLICACION'
docker compose up -d --wait
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini upgrade head
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini check
```

Backend en una terminal, si 18080 está libre:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:create_app --factory --app-dir backend --host 127.0.0.1 --port 18080 --no-access-log
```

Frontend en otra terminal, si 5173 está libre:

```powershell
Set-Location 'C:\Users\PC\Desktop\TESIS APLICACION'
.\scripts\frontend.ps1 dev
```

Abrir http://127.0.0.1:5173/ingresar y http://127.0.0.1:18080/health/ready. PostgreSQL local escucha en 55432 y Azurite en 10000. Detener procesos de terminal con Ctrl+C y servicios con `docker compose stop`, conservando volúmenes. Las dependencias existentes y versiones exactas se registran en `evidencias/verificacion-servicios.json` y locks; esta HU no añade librerías ni herramientas globales. React/Vite/TypeScript, FastAPI, SQLAlchemy/Alembic, PostgreSQL 17.11 y Azurite 3.37 mantienen la arquitectura modular actual.

Pruebas completas, ejecutar secuencialmente:

```powershell
.\.venv\Scripts\python.exe -m pytest -c backend/pyproject.toml backend/tests -q --junitxml=docs/evidencias/backend-tests.xml
.\scripts\frontend.ps1 test
.\scripts\frontend.ps1 build
.\scripts\e2e.ps1
.\.venv\Scripts\python.exe scripts/run-auth-e2e.py
.\.venv\Scripts\python.exe scripts/run-auth-e2e.py --admin
.\.venv\Scripts\python.exe scripts/run-auth-e2e.py --supervision
.\.venv\Scripts\python.exe scripts/run-auth-e2e.py --responsive
.\.venv\Scripts\python.exe scripts/run-auth-e2e.py --text
.\.venv\Scripts\python.exe scripts/run-auth-e2e.py --url
.\.venv\Scripts\python.exe scripts/run-auth-e2e.py --file
.\.venv\Scripts\python.exe scripts/run-auth-e2e.py --context
.\.venv\Scripts\python.exe scripts/run-auth-e2e.py --identity
.\.venv\Scripts\python.exe scripts/verify-demo-accounts.py
.\.venv\Scripts\python.exe scripts/verify-foundation.py
.\.venv\Scripts\python.exe scripts/verify-hu11-demo.py
.\.venv\Scripts\python.exe scripts/verify-hu11-migration.py
.\.venv\Scripts\python.exe scripts/verify-hu11-preservation.py
.\.venv\Scripts\python.exe scripts/verify-hu11-delivery.py
```

Los runners usan esquemas/objetos efímeros propios y puertos temporales; no tocar datos principales. Para otra instalación: seguir setup del README y los locks; las firmas privadas de conservación solo existen en este equipo. La prueba histórica aislada sí es reproducible en otro equipo desde cero.

## Guion de demostración ante el profesor

Consultar claves solo en `docs/local/ACCESOS_DEMO_LOCAL.txt`, fuera de Git. No proyectar ese archivo. No ejecutar restablecimientos de contraseña.

1. **A — Nuevo caso:** ingresar como Verificador → Nuevo análisis → Texto. Introducir texto explícitamente ficticio y contexto. Registrar, señalar código formal/fecha y PENDING. Abrir detalle y recargar: los valores se recuperan de PostgreSQL. Copiar código, abrir Bandeja → Consultar análisis por código y abrir el mismo detalle.
2. **B — Casos distintos:** registrar otro texto y un PDF de `docs/material-prueba/hu09/prueba-texto.pdf`, o un enlace manual. Comparar sus códigos diferentes. El PDF descargado conserva bytes originales. No editar SQL durante la exposición.
3. **C — Caso anterior:** desde `evidencias/hu11-demo-verification.json` abrir un detail_url o consultar un código HU-10 (7..11). Mostrar contenido, contexto original y PENDING junto al código formal nuevo. No se cambió fecha ni UUID. Los casos nuevos preparados 12..15 también se pueden recuperar por código. Ejecutar el preparador varias veces recupera los mismos cuatro casos sin duplicarlos.
4. **D — Técnica:** ejecutar la selección siguiente. Demuestra carreras reales en PostgreSQL, una única identidad ante reintento y códigos distintos para operaciones independientes, usando esquemas aislados. No requiere SQL manual.

```powershell
.\.venv\Scripts\python.exe -m pytest -c backend/pyproject.toml backend/tests/test_analysis_identity.py -q -k 'concurrent or shared'
```

Los códigos secuenciales mostrados en capturas de los esquemas de pruebas no son referencias a la base principal; para el recorrido en vivo usar los códigos del JSON demo principal.

## Límites y preparación posterior

HU-06 permanece **PARCIAL**: hay consulta individual funcional desde Bandeja, pero faltan Bandeja general/Historial y escenarios futuros. HU-09 permanece **PARCIAL exclusivamente por CA02 Azure cloud**: conservar/descargar objetos en Azurite no verifica Azure Blob Storage cloud. No se aprovisionó infraestructura cloud, invocó IA, agregó prioridad, score, indicadores ni veredicto.

Las pruebas responsive cubren Chromium en cinco tamaños, sin certificar todos los navegadores/dispositivos físicos. La secuencia es única dentro de esta base/esquema; fusionar instalaciones independientes requeriría una estrategia explícita. La recuperación individual requiere conocer el código; no existe listado histórico general todavía. Un número secuencial es una referencia visible, no un secreto ni credencial.

Para HU-12: leer sus CA/Gherkin y obtener autorización nueva; reutilizar UUID/código/fecha inmutables, definir estados e inicio/final de procesamiento por separado, errores/reintentos conservando identidad, permisos y contrato de proveedor. Revisar disponibilidad/costos/secretos y pruebas del futuro proveedor antes de conectar PLN. Esta entrega se detiene en HU-11, con repositorio local y servicios operativos.
