# Entrega HU-07 — Ingreso de contenido textual

Fecha: 4 de noviembre de 2026, America/Bogota. Proyecto local: `C:\Users\PC\Desktop\TESIS APLICACION`.

**HU-07 COMPLETADA:** cumple sus cinco criterios y tres escenarios originales. HU-01 a HU-05 siguen funcionando. **HU-06 permanece PARCIAL**, con su matriz actualizada: el registro/consulta de texto ahora funciona, pero Bandeja, Historial y acciones posteriores siguen pendientes. No se implementaron HU-08, HU-09, HU-10, HU-11 ni Foundry/PLN.

## Resultado funcional

El Verificador puede iniciar sesión, abrir Nuevo análisis, elegir Texto, escribir/pegar contenido y registrarlo. FastAPI valida la sesión, rol y datos; PostgreSQL confirma en una sola transacción un Content y un Analysis asociado en estado `PENDING`. La respuesta real confirma el registro y muestra UUID internos. El detalle consulta nuevamente el texto desde PostgreSQL y funciona después de recargar. Se puede continuar a Procesamiento, donde se consulta el caso pendiente sin ejecutar ni simular PLN.

La UI conserva el texto durante el envío y ante errores, bloquea envíos repetidos y mantiene una clave de idempotencia durante los reintentos del mismo texto. Se mantienen layout, menú móvil, estilos y confirmaciones de HU-06. Enlace, Archivo/imagen y contexto adicional permanecen pendientes y deshabilitados.

## Comprobación inicial y fuentes

Se verificaron Git limpio y `033896e`, Docker Engine 28.1.1, PostgreSQL/Azurite y los procesos existentes en 18080/5173. Se reutilizaron; no se duplicaron ni eliminaron servicios/volúmenes. Alembic confirmó `0002_auth_sessions` y `/health/ready` estaba ready.

Antes de modificar código se ejecutaron las **156 pruebas previas**: 81 backend, 29 frontend y 46 E2E, todas aprobadas, además de build y login real de las cuatro cuentas demo. Se leyó HU-07 completa y se revisaron Memoria, Capstone, arquitectura lógica, Content/Analysis y el prototipo Nuevo análisis. El documento original exige crear un caso asociado y continuar al procesamiento; por eso se crea el caso pendiente y se habilita su consulta, sin ejecutar el servicio PLN. No hay contradicción con el prompt: «continuar» se interpreta como acceso al caso pendiente, no como integración de IA autorizada.

## Endpoints y contrato

| Operación | Permiso | Comportamiento |
|---|---|---|
| `POST /api/v1/contents/text` | VERIFIER activo, sesión válida y Origin permitido | Registra texto + caso pendiente. 201 nuevo; 200 si se repite la misma solicitud ya confirmada |
| `GET /api/v1/contents/{content_id}` | VERIFIER creador del contenido y solicitante del caso | Recupera el registro desde PostgreSQL. Ajeno o inexistente: el mismo 404 |

POST recibe únicamente:

```json
{"raw_text":"Texto original a registrar","idempotency_key":"UUID de esta acción"}
```

El propietario se obtiene de `current_user`; campos adicionales como user_id/created_by se rechazan. El cliente no decide el dueño. DTO Pydantic de respuesta: content_id, analysis_id, created_by, raw_text, created_at, analysis_status; POST añade replayed. Los identificadores son UUID internos. No se devuelven contraseñas, hashes, cookies, scores ni resultados PLN.

Códigos adicionales: 401 sin sesión; 403 rol no autorizado/Origin no permitido; 422 campos/tipos/Unicode/texto inválidos; 409 reutilización de clave con texto diferente o una solicitud no disponible para ese usuario; 413 transporte excesivo; 503 seguro ante fallo de persistencia/consulta. Los errores no devuelven el texto recibido. Supervisor/Editor y Administrador no registran ni consultan estos contenidos: HU-07 atribuye la acción al Verificador. No se inventaron permisos de revisión posteriores.

## Datos y transacción

Se reutilizan las entidades existentes:

- `contents`: UUID, created_by de la sesión, content_type TEXT, raw_text exacto y timestamp técnico. No se ejecuta extracción/OCR ni se llenan campos de contexto de HU-10.
- `analyses`: UUID de caso, content_id, requested_by del usuario autenticado, idempotency_key y request_status PENDING; review_status NEW, attempt_count 0. Prioridad, score, explicación, modelo, inicio y finalización quedan nulos.
- `code` ya era obligatorio y único. Se utiliza `internal/<UUID hex>` exclusivamente como valor técnico requerido por ese esquema. No se expone como código periodístico ni implementa el formato/identificación formal de HU-11.

Content y Analysis se guardan y confirman juntos. Si falla la creación del caso, se revierte también el contenido: una prueba fuerza una restricción real de PostgreSQL en un esquema aislado, observa 503 y cero contenidos huérfanos; al retirar esa restricción de prueba, el mismo reintento se guarda.

**No fue necesaria una migración nueva:** no se agregaron ni duplicaron tablas/columnas/restricciones. Se ejecutaron `alembic upgrade head` y `alembic check` contra PostgreSQL real; resultado `0002_auth_sessions` y `No new upgrade operations detected`. Las pruebas aplican Alembic desde cero en esquemas aislados, conservando las nueve tablas de la aplicación.

## Validación, seguridad e idempotencia

Texto: obligatorio, no vacío ni solo espacios; máximo **100 000 caracteres Unicode**, sin trim ni normalización del contenido almacenado. Se conservan tildes, emojis, espacios y saltos de línea enviados. Se rechazan NUL y Unicode inválido porque PostgreSQL/UTF-8 no pueden representarlos de forma segura. La validación se aplica tanto en UI como en FastAPI; el contador frontend cuenta puntos de código, coherente con Python.

El textarea del navegador puede normalizar sus propios finales de línea según HTML; el servidor no transforma el payload recibido. Se verificó por API la preservación de LF y CRLF y por navegador la igualdad exacta entre el valor enviado y recuperado.

Transporte: máximo **1 500 000 bytes** para este POST, también en solicitudes sin Content-Length/chunked. Un middleware ASGI acumula únicamente hasta ese límite antes de parsear JSON y devuelve 413 al excederlo. El presupuesto cubre 100 000 caracteres Unicode incluso con escapes JSON; no se limita arbitrariamente a ASCII. No cambia los otros endpoints.

Idempotencia:

1. El formulario genera crypto.randomUUID para una acción y conserva esa clave mientras reintenta el mismo texto.
2. `Analysis.idempotency_key` ya tiene UNIQUE en PostgreSQL. Una repetición con mismo propietario/texto recupera el caso original; una clave reutilizada con datos incompatibles devuelve 409 sin modificarlo.
3. Ante solicitudes concurrentes que comenzaron antes de ver la creación, la UNIQUE determina un ganador y el rollback de las otras elimina su contenido provisional. Las otras respuestas recuperan el registro confirmado.
4. En la prueba de cuatro solicitudes concurrentes se observan una respuesta 201 y tres 200, un solo Content y un solo Analysis.
5. Dos acciones intencionales con claves distintas pueden guardar exactamente el mismo texto. No hay deduplicación global por hash del texto. «Registrar otro contenido» inicia explícitamente otra acción.

La clave y el borrador permanecen en memoria, no en almacenamiento web. Si se abandona/recarga por completo un formulario sin confirmación, se pierde ese estado local; no se afirma recuperación automática de borradores ni deduplicación entre acciones nuevas tras esa pérdida. La UI conserva el texto mientras permanece abierta y un reintento de red usa la misma clave. El registro confirmado se recupera por su URL estable.

Autorización y privacidad: cookies HttpOnly, sesiones revocables, Origin/CORS y no-store se conservan. La escritura revalida al usuario con bloqueo FOR SHARE hasta el COMMIT para impedir un cambio de rol incompatible durante la transacción. GET exige tanto propietario del Content como solicitante del Analysis. Ajeno/inexistente da el mismo 404. Texto con HTML se presenta mediante nodos de texto React dentro de pre, nunca dangerouslySetInnerHTML. No se registra raw_text en logs ni se habilita logging SQL con parámetros. No se agregó Foundry, prioridades, veredictos o decisiones automáticas.

## Frontend y rutas

| Ruta | Funcionalidad actual |
|---|---|
| `/nuevo-analisis` | Formulario Texto funcional, solo VERIFIER; las otras modalidades siguen pendientes |
| `/contenidos/:contentId` | Detalle privado recuperado por GET, con texto literal, UUID y estado real |
| `/procesamiento?contenido=UUID` | Consulta del caso propio pendiente y enlace a su texto; ejecución/seguimiento de PLN siguen pendientes |
| `/procesamiento` sin contenido | Presentación pendiente existente, sin progreso ni datos ficticios |
| Bandeja/Resultado/Historial | Conservan sus límites funcionales de HU-06; no hay nuevas consultas/operaciones de esas historias |

El formulario explica obligatoriedad/límite, conserva el texto ante fallo, muestra «Registrando contenido…», evita dobles clics y confirma solo cuando llega la respuesta. Los enlaces del registro usan el UUID recibido, sin depender del estado temporal para el detalle. La pestaña Texto es accesible; otras modalidades están deshabilitadas con explicación. La navegación Nuevo análisis aparece como función de texto para Verificador; una URL directa de otro rol sigue denegada.

## Criterios de aceptación originales

Descripción: «Como verificador, quiero registrar un texto para solicitar su análisis, para crear un caso trazable de triaje».

| Criterio literal | Evidencia ejecutada | Estado |
|---|---|---|
| CA01: La vista Nuevo análisis contiene un campo para ingresar texto y una acción de registro o envío. | Textarea etiquetado, pestaña Texto y Registrar contenido; unit tests y Chromium en cinco anchos | Cumplido |
| CA02: El sistema valida que el texto no esté vacío ni contenga solo espacios. | Validación UI sin envío; API 422 y cero Content/Analysis para vacío, espacios y blancos Unicode | Cumplido |
| CA03: El contenido se guarda vinculado al usuario que lo registró. | created_by/requested_by de sesión; DTO; COMMIT y recuperación por nueva conexión; user_id ajeno rechazado | Cumplido |
| CA04: El sistema confirma la creación del caso y permite continuar al procesamiento. | Content + Analysis PENDING reales; confirmación y UUID de ambos; Continuar al procesamiento consulta de nuevo el caso y muestra PLN pendiente | Cumplido, sin ejecutar IA |
| CA05: El botón de envío evita registros duplicados por clics repetidos mientras se procesa la solicitud. | Guarda de envío + botón deshabilitado; doble clic de Chromium, reintento de red con misma clave y concurrencia PostgreSQL con una sola creación | Cumplido |

No quedan criterios HU-07 pendientes. El alcance «continuar al procesamiento» no se usa para afirmar integración de IA ni HU-11 implementadas.

## Escenarios Gherkin originales

| Escenario | DADO / CUANDO / ENTONCES originales | Resultado y evidencia |
|---|---|---|
| E1 — Texto válido | he iniciado sesión como verificador / ingreso texto no vacío y confirmo el registro / el contenido queda guardado y se crea un caso asociado | Aprobado: pruebas HTTP/PG, nueva conexión y Chromium; contenido y caso asociados al creador, estado PENDING, detalle tras recarga |
| E2 — Texto vacío | estoy en Nuevo análisis / envío un campo de texto vacío o con espacios / se muestra un error y no se crea un caso vacío | Aprobado: UI muestra error, no envía; API directa 422, tablas sin registros creados |
| E3 — Envío repetido | estoy registrando un texto válido / presiono Enviar repetidas veces durante el procesamiento / no se generan casos duplicados por la misma acción | Aprobado: doble clic real, un solo POST exitoso, reintentos 200 con mismo UUID; cuatro solicitudes concurrentes crean un solo caso en PostgreSQL |

## Pruebas finales

| Suite | Aprobadas | Fallos/skips | Evidencia |
|---|---:|---:|---|
| Backend completo | 105 (81 anteriores + 24 HU-07) | 0 | `evidencias/backend-tests.xml` |
| Frontend completo | 39 (29 anteriores + 10 HU-07) | 0 | `evidencias/frontend-tests.xml` |
| E2E fundamentos | 2 | 0 | `evidencias/e2e-tests.xml` |
| E2E HU-03 | 8 | 0 | `evidencias/hu03-e2e-tests.xml` |
| E2E HU-04 | 6 | 0 | `evidencias/hu04-e2e-tests.xml` |
| E2E HU-05 | 6 | 0 | `evidencias/hu05-e2e-tests.xml` |
| E2E HU-06 | 24 | 0 | `evidencias/hu06-e2e-tests.xml` |
| E2E HU-07 | 10 | 0 | `evidencias/hu07-e2e-tests.xml` |
| **Total** | **200** | **0** | 44 nuevas frente a 156 |

`hu07-backend-tests.xml` contiene los 24 casos extraídos de la misma ejecución completa, sin contarlos otra vez. Se ejecutaron compilación TypeScript/Vite, Ruff, compileall, Alembic, salud y conservación de fuentes/datos/credenciales. Las advertencias conocidas de TestClient/HTTPX y variables de color de Node no son fallos.

Cobertura backend: Unicode/LF/CRLF/HTML literal, vacío/blancos/tamaño/NUL/surrogate inválido, campos/tipos, sesión/roles, propiedad y no spoofing, COMMIT/nueva conexión, idempotencia/concurrencia, rollback sin huérfanos, límite de transporte fijo/chunked, Origin y logout. No se utiliza SQLite ni mocks de persistencia.

Cobertura frontend: validación, texto conservado, indicador/bloqueo de envío, confirmación recibida, misma clave tras fallo, nueva clave para otro registro, 503, detalle literal y error 404. Estos tests usan dobles HTTP de presentación, identificados en el archivo; no acreditan persistencia.

Las diez E2E se ejecutan en Chromium con FastAPI/PostgreSQL reales a **360, 390, 768, 1280 y 1440 px**. Cada ancho prueba menú, formulario, error vacío, pérdida de conexión mediante `setOffline` real, conservación/reintento, doble clic, POST/GET, recarga, texto original literal, procesamiento pendiente, logout, IDOR entre dos verificadores aislados y permisos Supervisor/Administrador. No se simulan respuestas para estos flujos. El segundo Verificador existe solo en el esquema temporal E2E, no en las cuentas de aplicación.

La regresión HU-06 se actualizó únicamente donde la presentación Nuevo análisis pasa a formulario funcional; se conserva su matriz y los otros escenarios. El resto de pruebas anteriores también pasó después de integrar HU-07.

## Capturas revisadas y evidencia técnica

| Recorrido | Escritorio | Móvil |
|---|---|---|
| Formulario con texto de prueba claramente identificado | [1280](evidencias/hu07-formulario-1280.png) | [390](evidencias/hu07-formulario-390.png) |
| Confirmación real y UUID | [1280](evidencias/hu07-confirmacion-1280.png) | [390](evidencias/hu07-confirmacion-390.png) |
| Texto recuperado después de recargar | [1280](evidencias/hu07-detalle-1280.png) | [390](evidencias/hu07-detalle-390.png) |
| Continuación al caso pendiente | [1280](evidencias/hu07-pendiente-1280.png) | [390](evidencias/hu07-pendiente-390.png) |

Se revisaron tamaños, alineación, controles y texto; no hay desbordamiento de página. Una captura inicial mostraba un artefacto del enlace de salto fuera de viewport durante screenshot de página completa desplazada; se añadió clip-path cuando no tiene foco, manteniendo su acceso por teclado, y se repitieron las matrices afectadas.

Las capturas y textos son fixtures de prueba explícitos en esquemas PostgreSQL aislados; **no son análisis ni noticias reales**. No contienen contraseñas/cookies. La persistencia se acredita por SQLAlchemy en una conexión nueva y por GET reales después de recargar, no por las capturas solas. `evidencias/hu07-delivery-check.json` consolida conteos, SHA-256 de imágenes, preservación y estado de las historias sin incluir contenido privado.

## Archivos creados/modificados

| Ruta | Responsabilidad |
|---|---|
| `backend/app/contents/__init__.py` | Módulo HU-07 |
| `backend/app/contents/schemas.py` | Entrada/salida Pydantic y validación de texto |
| `backend/app/contents/router.py` | POST/GET, dependencias de sesión/rol/Origin y errores seguros |
| `backend/app/contents/service.py` | Persistencia atómica, caso PENDING, idempotencia y consulta por propietario |
| `backend/app/contents/limits.py` | Límite ASGI acotado a la carga HU-07 |
| `backend/app/main.py` | Registra router y middleware de tamaño |
| `frontend/src/TextRegistration.tsx` | Formulario, estado, idempotencia y confirmación |
| `frontend/src/ContentDetail.tsx` | Consulta protegida y estado pendiente tras recarga |
| `frontend/src/content-api.ts` | DTOs y mensajes contextualizados para contenido |
| `frontend/src/App.tsx`, `auth.tsx` | Rutas y permisos de texto/detalle; integra sin duplicar layout |
| `frontend/src/ui/AppLayout.tsx`, `ui.css` | Navegación Texto por rol, estilos del formulario/detalle y ajuste del enlace de salto |
| `frontend/src/ui/PendingView.tsx`, `frontend/tests/responsive.test.tsx` | Retira el formulario pendiente sustituido por HU-07 y actualiza su prueba de presentación |
| `backend/tests/test_text_content.py` | 24 pruebas de integración reales |
| `frontend/tests/TextRegistration.test.tsx` | 10 pruebas UI con dobles explícitos |
| `tests/e2e/text-content.spec.ts`, `playwright.text.config.ts` | 10 pruebas completas en cinco anchos |
| `tests/e2e/responsive.spec.ts` | Actualiza la expectativa de Nuevo análisis funcional |
| `scripts/run-auth-e2e.py` | Opción --text y segundo Verificador exclusivamente aislado |
| `scripts/verify-hu07-preservation.py`, `verify-hu07-delivery.py` | Firmas de conservación, revisión de secretos y evidencia consolidada |
| `scripts/verify-foundation.py` | Alcance HU-07 y servicios/fuentes intactos |
| `README.md`, `docs/ENTREGA_HU06.md`, este informe y evidencias | Instrucciones, matriz actualizada y resultados |

No se modificaron documentos originales de Contexto, dependencias, herramientas globales ni configuración de Windows. Se mantienen las versiones anteriores; inventario ejecutado en `evidencias/verificacion-servicios.json`.

## Conservación de cuentas y estado HU-06

Las cuatro cuentas demo conservan sus contraseñas, roles y relaciones. No se ejecutó reset ni preparación de cuentas de aplicación. Sus logins HTTP/Chromium y logout/revocación siguen aprobados. El archivo privado continúa excluido de Git y restringido al usuario local:

`C:\Users\PC\Desktop\TESIS APLICACION\docs\local\ACCESOS_DEMO_LOCAL.txt`

Las pruebas de escritura crean y limpian únicamente sus esquemas generados. No se añadieron noticias ni contenidos de demostración automáticamente a la base principal. Una comprobación visual adicional en la aplicación principal escribió únicamente un borrador en memoria y lo descartó sin enviarlo.

`verify-hu07-preservation.py` firma los registros preexistentes y el archivo privado; comprueba que no se eliminaron ni cambiaron. Permite nuevas altas legítimas de contenido y excluye sesiones, que login/logout crean/revocan. No guarda claves ni texto en los informes; la firma está en `.local`, fuera de Git. Si después se cambian roles/relaciones legítimamente, detectará esa diferencia sin restaurarlos.

HU-06 mantiene CA02/CA03 y escenarios pendientes de Bandeja/Historial y otras acciones posteriores. Su matriz se actualizó para incluir el formulario, POST, persistencia, confirmación, consulta y recarga reales de texto. Ese avance no convierte toda HU-06 en DONE.

## Inicio y guion de demostración

Los servicios quedan operativos. Abrir `http://127.0.0.1:5173/ingresar`, consultar las credenciales solo en el archivo privado e ingresar como Verificador.

1. Abrir Nuevo análisis y seleccionar Texto.
2. Pegar, por ejemplo: «EJEMPLO TÉCNICO HU-07. Este texto es una prueba de registro; no representa una noticia ni un análisis de IA» y añadir otra línea.
3. Pulsar Registrar contenido. Mostrar la confirmación del backend y ambos UUID internos.
4. Abrir contenido registrado, comparar el texto original y recargar: permanece porque se recupera de PostgreSQL.
5. Continuar al procesamiento: mostrar el estado PENDING y la explicación de que PLN todavía no se ejecuta.
6. Volver a Nuevo análisis, dejar vacío o solo espacios y pulsar Registrar: se muestra la validación.
7. Cerrar sesión y abrir el enlace del contenido: solicita login; GET sin sesión devuelve 401.

No editar SQL durante la exposición. Los casos de concurrencia, recuperación por conexión nueva y propiedad cruzada se pueden reproducir con `pytest backend/tests/test_text_content.py` según los comandos siguientes.

Si se requiere recuperar el entorno después de un reinicio, PowerShell:

```powershell
Set-Location 'C:\Users\PC\Desktop\TESIS APLICACION'
docker compose up -d --wait
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini upgrade head
```

Backend en una terminal, solo si no funciona ya en 18080:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:create_app --factory --app-dir backend --host 127.0.0.1 --port 18080 --reload
```

Frontend en otra terminal desde el proyecto, solo si 5173 no está en uso:

```powershell
.\scripts\frontend.ps1 dev
```

Detener con Ctrl+C y `docker compose stop`, conservando volúmenes. No regenerar credenciales ni duplicar procesos.

Reproducir la batería completa con Chromium local y PostgreSQL/Azurite encendidos:

```powershell
.\.venv\Scripts\python.exe -m pytest -c backend/pyproject.toml backend/tests -q --junitxml=docs/evidencias/backend-tests.xml
.\scripts\frontend.ps1 test
.\scripts\frontend.ps1 build
.\.venv\Scripts\python.exe -m ruff check backend/app backend/tests
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini check
.\scripts\e2e.ps1
.\.venv\Scripts\python.exe scripts/run-auth-e2e.py
.\.venv\Scripts\python.exe scripts/run-auth-e2e.py --admin
.\.venv\Scripts\python.exe scripts/run-auth-e2e.py --supervision
.\.venv\Scripts\python.exe scripts/run-auth-e2e.py --responsive
.\.venv\Scripts\python.exe scripts/run-auth-e2e.py --text
.\.venv\Scripts\python.exe scripts/verify-demo-accounts.py
.\.venv\Scripts\python.exe scripts/verify-foundation.py
.\.venv\Scripts\python.exe scripts/verify-hu07-delivery.py
```

Runners E2E secuenciales por usar 18081/5174; detienen sus procesos y eliminan solo sus esquemas propios. No hay traces/videos con credenciales. Los XML se sanitizan y los identificadores de tests de texto no incluyen el cuerpo completo.

## Limitaciones y recomendación HU-08

No hay borradores persistentes, Bandeja, búsqueda, Historial de cambios, edición/borrado de contenido ni asignación de casos. El acceso actual requiere rol Verificador incluso para registros propios después de un cambio de rol; revisar permisos futuros antes de añadir supervisión editorial. La consulta no es un historial general ni una búsqueda.

La deduplicación protege la misma acción/clave; no puede reconocer una nueva acción tras perder la clave por recarga completa. El límite de 100 000 caracteres y transporte de 1,5 MB es técnico y explícito. Revisar límites/cuotas con el volumen real antes de producción. No se afirmó que la aplicación esté desplegada; Azure requerirá HTTPS/Secure y secretos externos como ya se documentó.

HU-11 deberá definir la identificación formal de análisis distinguiéndola del código interno técnico actual, conservando UUID/relaciones. No se la declara implementada por haber creado UUID y timestamps.

Para HU-08, leer todos sus criterios/Gherkin y diseñar ingreso de enlaces usando el mismo layout y tipos existentes. Antes de habilitar obtención remota, definir validación de URL, límites/timeout, redirecciones, protección SSRF y preservación del texto recuperado; probarlo con servicios controlados sin inventar resultados. No se implementó ninguna de esas operaciones ni IA. **La tarea se detiene en HU-07 y requiere nueva autorización para HU-08.**
