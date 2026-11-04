# Entrega HU-08 — Registro de enlaces como fuente

HU-08 implementa el registro privado de enlaces con extracción real HTTP/HTTPS, revisión explícita del texto, alternativa manual y persistencia transaccional en PostgreSQL. Solo un Verificador activo puede utilizar las operaciones. El caso se crea `PENDING`, sin ejecución de PLN, prioridad, score, modelo, código periodístico HU-11 ni asignación editorial. No se implementa HU-09.

Implementación registrada en el commit local `a086c8a`; repositorio sin publicación remota.

## Fuentes y decisiones

Se revisaron HU-08 completa (cinco criterios y tres Gherkin) de `Contexto/HU_TP1_30_Historias_Usuario.docx`, Memoria, Capstone, modelo `Content`/`Analysis`, componentes Content Intake/Repository/Security y prototipo Nuevo análisis (figura con modalidades Texto/Enlace/Archivo). Los originales permanecen intactos; `verify-foundation.py` compara sus 18 hashes. El commit previo verificado fue `53e722e`: 200 pruebas aprobadas antes de editar.

Antes de implementar se definió: CA01/CA05 mediante validación independiente UI/API; CA02 mediante URL original en Content y lectura posterior; CA03 mediante HTTP/TLS controlado y adopción explícita; CA04 mediante errores comprensibles y registro manual. Se reutilizan layout, sesión HttpOnly, Origin, RBAC, transacción e idempotencia de HU-07. No hay nuevo servicio, navegador de scraping ni dependencia Azure.

Decisiones sencillas ante ambigüedades:

- Se requiere texto asociado no vacío para crear un caso útil. La recuperación y el registro son acciones distintas. Registrar manualmente no solicita la URL.
- Una URL HTTP(S) sintácticamente válida puede guardarse como referencia manual aunque su descarga esté bloqueada. Esto no acredita que la fuente sea pública o accesible; nunca permite saltarse la política de red.
- La URL original, incluidos caracteres Unicode, fragmento y parámetros, se conserva literalmente. Solo se normalizan host IDNA y ruta para el transporte. Los fragmentos no se envían por HTTP.
- La vista previa no sustituye texto manual. «Usar texto recuperado» adopta explícitamente el resultado; editarlo lo convierte en MANUAL. Cambiar URL invalida resultado y prueba de recuperación; borra el texto adoptado automáticamente, conserva el manual y muestra aviso. Se descartan respuestas tardías por versión y AbortController.

## Archivos y estructura

| Archivo | Responsabilidad |
|---|---|
| `backend/app/contents/extraction.py` | Validación URL, política IP/DNS, conexión fijada, TLS, límites, parser HTML |
| `backend/app/contents/receipts.py` | Prueba HMAC de procedencia automática, ligada a usuario/URL/texto/tiempo |
| `backend/app/contents/{router,schemas,service,limits}.py` | Contratos, endpoints, permisos, detalle, transporte e idempotencia compartidos |
| `backend/app/{main,models}.py`, `backend/app/core/config.py` | Inicialización, procedencia persistente y configuración opcional de firma |
| `backend/migrations/versions/0003_url_origin.py` | Migración aditiva de procedencia |
| `frontend/src/UrlRegistration.tsx` | Formulario Enlace, recuperación, revisión, fallback y confirmación |
| `frontend/src/{TextRegistration,ContentDetail}.tsx`, `content-api.ts`, `ui/ui.css` | Pestañas, detalle URL/procedencia y componentes/estilos comunes |
| `backend/tests/test_url_content.py` | 71 pruebas HU-08, incluyendo HTTP/TLS reales y PostgreSQL aislado |
| `frontend/tests/UrlRegistration.test.tsx` | 12 pruebas de validaciones y carreras de interfaz con dobles HTTP identificados |
| `frontend/tests/responsive.test.tsx` | Enlace habilitado; Archivo continúa pendiente |
| `tests/e2e/url-content.spec.ts`, `tests/playwright.url.config.ts` | 10 recorridos Chromium en cinco anchos |
| `tests/e2e/responsive.spec.ts` | Respeta límite de login existente al recorrer los perfiles repetidamente |
| `scripts/{hu08_fixture,hu08_test_app}.py` | Servidores HTTP/TLS y adaptador exclusivo de pruebas aisladas |
| `scripts/run-auth-e2e.py` | Nueva opción `--url`; exclusión de suites simultáneas por puertos compartidos |
| `scripts/run-link-demo.py` | Demostración aislada reproducible, mismas claves locales sin modificar la base principal |
| `scripts/verify-hu08-{preservation,demo,delivery}.py` | Conservación, demo real y resumen final/verificación de secretos |
| `.env.example`, `README.md`, `docs/ENTREGA_HU06.md` | Configuración e instrucciones/matriz actualizadas |
| `backend/tests/test_persistence.py`, `scripts/verify-foundation.py` | Revisión Alembic esperada actualizada, conservando las comprobaciones originales |
| `docs/evidencias/hu08-*`, `baseline-hu07/` | XML, JSON, capturas y copias de evidencia anterior desde Git |

El proyecto conserva `frontend/`, `backend/`, `docs/`, `scripts/`, `tests/` y `Contexto/`. Versiones del entorno: Python 3.12.4, FastAPI 0.162.0, SQLAlchemy 2.1.8, Alembic 1.20.1, psycopg 3.3.7, PostgreSQL 17.11, Node 24.22.1, React 19.3.1, Vite 8.3.5, TypeScript 5.9.3 y Playwright 1.56.1. No se instaló herramienta global. `cryptography` ya estaba presente en el lock y se utiliza solo para generar el certificado efímero del servidor de pruebas.

## Endpoints y persistencia

| Operación | Contrato |
|---|---|
| `POST /api/v1/contents/url/extract` | `{source_url}` → `status: READY/NO_TEXT/FAILED`, mensaje fijo seguro, `text` o null y comprobación de recuperación solo en READY |
| `POST /api/v1/contents/url` | `{source_url, raw_text, text_origin: MANUAL/AUTOMATIC, idempotency_key, extraction_receipt?}` → 201 nuevo / 200 reintento / 409 clave incompatible |
| `GET /api/v1/contents/{content_id}` | Detalle propio TEXT o URL; incluye URL original, procedencia, texto, estado y UUID técnicos |
| `POST /api/v1/contents/text` | Operación HU-07 preservada |

Las mutaciones exigen Origin permitido y sesión vigente, rol VERIFIER y estado activo. El servidor vuelve a comprobar/bloquear el rol durante la transacción. No acepta `created_by`. Supervisor/Administrador reciben 403; sin sesión 401; otro Verificador recibe 404 genérico en detalle. Respuestas privadas `no-store`; no se envían cookies, tokens, autenticación ni Referer al sitio externo.

`Content` conserva `source_url`, tipo URL, `raw_text`, creador/fecha y nueva columna nullable `text_origin VARCHAR(16)` con CHECK MANUAL/AUTOMATIC. Los textos anteriores continúan válidos con origen null. En automático se guarda además `extracted_text` y `extraction_status=READY`; en manual `extracted_text=null`, estado NOT_REQUESTED: no se afirma una extracción por registrar el fallback. Los fallos previos de recuperación son estados de UI y no se inventan como resultados persistidos.

`Analysis` se crea atómicamente junto al contenido, con propietario real, UUID y código técnico interno, estado PENDING y campos PLN vacíos. La clave única existente serializa concurrencia; un reintento debe coincidir en usuario, tipo, URL, texto y procedencia. El rollback evita contenidos huérfanos. Una clave perdida tras recargar el formulario no deduplica una nueva acción intencional.

La procedencia AUTOMATIC requiere HMAC válido vinculado al usuario, URL exacta y hash del texto, válido 10 minutos. Un cliente no puede atribuir automáticamente texto arbitrario. La repetición de una transacción ya confirmada sigue siendo posible aunque venza la comprobación. La firma no es sesión ni se persiste. `LINK_RECEIPT_SECRET` vacío genera una clave aleatoria por proceso: tras reiniciar debe recuperarse otra vez; para múltiples workers/réplicas Azure configurar una clave aleatoria estable de al menos 32 caracteres mediante secreto externo. Nunca añadir la clave a Git.

Migración `0003_url_origin` aplicada contra PostgreSQL real y `alembic check` sin operaciones pendientes. Añade columna/CHECK; no elimina ni reescribe valores. `verify-hu08-preservation.py` captura hashes de las columnas originales antes de migrar y compara después, incluyendo usuarios, roles, relaciones y archivo privado. Permite altas nuevas, exige conservar todos los registros preexistentes.

## Diseño de seguridad de extracción

El cliente utiliza `http.client.HTTPResponse` sobre un socket numérico propio. No se usa `requests.get()` ni un cliente que vuelva a resolver el hostname después de validarlo. Referencias consultadas: [OWASP SSRF Prevention](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html) y [Python http.client](https://docs.python.org/3.12/library/http.client.html).

1. URL: solo HTTP/HTTPS, host válido, sin userinfo, controles, espacios, barras inversas, zona IPv6 ni escapes incompletos; longitud 4096. Extraer solo por puerto estándar 80/443.
2. DNS: resolución con límite de 2 s, como máximo cuatro trabajos daemon; un resolver bloqueado no genera cola/pool ilimitados. Todas las direcciones deben ser globales: una respuesta pública/privada mixta se rechaza entera.
3. IP: se bloquean loopback, privadas, link-local, reservadas, multicast, no globales, IPv4 mapeado/túneles IPv6 y prefijos NAT64 conocidos; también rangos especiales 192.0.0/24, 192.88.99/24 y dirección virtual Azure 168.63.129.16. Los metadatos link-local quedan bloqueados. Se rechazan nombres locales/internos conocidos.
4. Conexión: `socket(AF_INET/AF_INET6).connect((IP_validada, puerto))`, sin DNS adicional. HTTPS usa `ssl.create_default_context()`, SNI y verificación del hostname original con CERT_REQUIRED. No existe `verify=False`. Se ignoran proxies del entorno al no usarlos.
5. Redirecciones: máximo tres; cada destino se valida, resuelve y fija por separado. No se descargan cuerpos de redirección ni se reenvían credenciales/cookies. Se bloquea el salto público → metadatos/privado.
6. Recursos: conexión/TLS máximo 3 s; total de red 10 s compartido entre saltos y resolución, con temporizador que interrumpe el socket incluso ante goteo. Cuatro extracciones concurrentes por proceso; sin cola adicional. Respuesta hasta 1 MiB en bloques de 8192 bytes con comprobación durante lectura; máximo 100 000 caracteres útiles. Cabeceras/framing/trailers agregados hasta 32 KiB y línea hasta 8 KiB. Los límites pueden rechazar fuentes técnicamente válidas.
7. MIME admitidos explícitamente: text/html, application/xhtml+xml, text/plain. Se rechazan binarios, controles, MIME desconocido, charset inválido, HTTP distinto de 200 y codificación comprimida distinta de identity. Al rechazar compresión no existe expansión de gzip/brotli. El límite de transporte entrante compartido es 1 500 000 bytes, incluso sin Content-Length.
8. `HTMLParser` extrae texto, omitiendo head/script/style/noscript/nav/footer/aside/form/iframe/svg/template. No ejecuta código, modelos ni instrucciones del contenido. No carga recursos secundarios ni guarda HTML completo. React muestra texto escapado en `pre`, sin inyección de HTML.

Los errores públicos son mensajes fijos: nunca incluyen URL, query, cuerpo externo, cookie ni excepción de red. Las URL se envían en JSON de POST, no en rutas/query de la API. Los scripts de arranque usan `--no-access-log`. No hay logging de cuerpos ni cliente HTTP verboso.

## Criterios originales y escenarios

| Criterio literal del DOCX | Implementación y evidencia | Estado |
|---|---|---|
| CA01: El formulario acepta direcciones web con formato HTTP o HTTPS válido. | UI y Pydantic independientes; tests HTTP y HTTPS reales, Unicode/IDNA | Cumplido |
| CA02: El enlace original queda asociado al contenido creado. | source_url literal; transacción/lectura nueva conexión PostgreSQL y detalle/recarga Chromium | Cumplido |
| CA03: Cuando es posible obtener texto legible del enlace, se prepara para el flujo de análisis. | HTML real → vista previa → adopción → texto persistido; caso PENDING sin ejecutar PLN | Cumplido |
| CA04: Si la extracción no está disponible o falla, se informa el problema y se permite ingresar texto manualmente. | READY/NO_TEXT/FAILED diferenciados; HTTP 403/404/500, DNS/TLS/timeout/seguridad; fallback guardado como MANUAL | Cumplido |
| CA05: Un enlace con formato inválido se rechaza antes de solicitar el procesamiento. | UI no envía, API 422 antes de resolver; ningún procesamiento PLN implementado | Cumplido |

| Gherkin original (DADO / CUANDO / ENTONCES) | Ejecución |
|---|---|
| E1: he iniciado sesión y dispongo de un enlace público válido / lo registro como fuente / el sistema conserva la URL y utiliza el texto recuperable si está disponible | HTTP/TLS controlado, URL lógica pública con adaptador explícito, vista previa y adopción; SQL real, GET y recarga en cinco anchos. No se afirma haber accedido a una noticia pública real. |
| E2: estoy en Nuevo análisis / ingreso un enlace sin formato web válido / el sistema solicita corregirlo y no inicia el análisis | Validaciones UI/API y Chromium, sin red saliente para formato inválido. |
| E3: ingreso una URL válida cuya página no puede extraerse / solicito analizar el contenido / el sistema informa la limitación y permite aportar el texto manualmente | HTTP 403 real controlado, mensaje, texto preservado, fallback manual y persistencia/recarga. La acción registra el caso; ejecutar PLN pertenece a otra HU. |

No quedan criterios originales pendientes de HU-08. HU-06 permanece PARCIAL: Texto y Enlace funcionales, Bandeja/Historial/otras acciones todavía pendientes.

## Pruebas y evidencias

Verificación final: **293 aprobadas**: 176 backend (71 específicas de HU-08), 51 frontend (12 nuevas), 66 Chromium (10 nuevas). Sin fallos ni omitidas en los XML finales. La línea base fue 200. Ruff, TypeScript/Vite, Alembic upgrade/check, readiness y cuatro cuentas comprobados. Resumen y hashes: [hu08-verificacion.json](evidencias/hu08-verificacion.json); suite nueva: [backend](evidencias/hu08-backend-tests.xml), [Chromium](evidencias/hu08-e2e-tests.xml); [demostración real aislada](evidencias/hu08-demo-verification.json).

Los tests backend realizan HTML/HTTP/HTTPS reales contra `ThreadingHTTPServer`, certificados efímeros con hostname válido y CA de prueba explícita. Se verifica además que la CA no confiable o hostname distinto fallen. Un adaptador exclusivo de pruebas traduce una IP pública lógica validada al socket local de fixture; no es una excepción en producción y no acredita acceso real a esa IP en Internet. El conector de producción se prueba separadamente en IPv4/IPv6 comprobando la IP numérica exacta y ausencia de segunda resolución. Se prueban respuestas DNS mixtas/rebinding, redirecciones privadas, límite DNS/concurrencia, streaming sin Content-Length, tamaño, MIME, compresión, HTML malformado y Unicode.

Cada prueba de integración utiliza esquema PostgreSQL efímero propio, migraciones reales y cuentas de prueba aleatorias. Los dobles HTTP de Vitest prueban estados/carreras, nunca se presentan como prueba de persistencia. Chromium usa React, FastAPI, HTTP/TLS controlado y PostgreSQL reales en 360/390/768/1280/1440 px; cubre menú, E1/E2/E3, fallback, interrupción offline/reintento con misma clave, duplicado idempotente, detalle/recarga, propiedad y permisos. Se revisaron capturas escritorio/móvil sin desbordamiento horizontal.

Capturas: [preview móvil](evidencias/hu08-preview-390.png), [preview escritorio](evidencias/hu08-preview-1280.png), [confirmación móvil](evidencias/hu08-confirmacion-390.png), [confirmación escritorio](evidencias/hu08-confirmacion-1280.png), [detalle móvil](evidencias/hu08-detalle-390.png), [detalle escritorio](evidencias/hu08-detalle-1280.png), [fallback móvil](evidencias/hu08-fallback-390.png), [fallback escritorio](evidencias/hu08-fallback-1280.png). Son contenido de prueba identificado, sin claves/tokens privados.

Las evidencias originales de archivos regenerados se conservaron desde `53e722e` en `evidencias/baseline-hu07/`. Los archivos de entrega anteriores conservan sus resultados históricos. Durante la verificación se corrigió el ritmo de login de la suite responsive para respetar 30 intentos/IP/minuto; no se desactivó el limitador. Se corrigieron dos expectativas de tests (IDNA y saneamiento nativo de input URL) y se ejecutaron de nuevo. Warning pendiente no bloqueante: FastAPI/Starlette deprecian su integración TestClient con httpx; requiere revisar dependencia en mantenimiento, sin instalar otra biblioteca durante HU-08.

## Inicio y parada en Windows

Desde PowerShell, en `C:\Users\PC\Desktop\TESIS APLICACION`:

```powershell
docker compose up -d --wait
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini upgrade head
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini check
# Terminal backend
.\.venv\Scripts\python.exe -m uvicorn app.main:create_app --factory --app-dir backend --host 127.0.0.1 --port 18080 --no-access-log
# Otra terminal: frontend
.\scripts\frontend.ps1 dev
```

Aplicación: `http://127.0.0.1:5173/ingresar`; API readiness: `http://127.0.0.1:18080/health/ready`. PostgreSQL local 55432, Azurite 10000; este último no participa en la extracción. No iniciar una segunda instancia si los puertos ya están operativos. `Ctrl+C` detiene cada servidor; `docker compose stop` conserva volúmenes. Nunca usar `down -v`.

Suite reproducible (runners E2E **secuenciales**, puertos temporales 18081/5174 y bloqueo local 18083):

```powershell
.\.venv\Scripts\python.exe -m pytest -c backend/pyproject.toml backend/tests -q --junitxml=docs/evidencias/backend-tests.xml
.\.venv\Scripts\python.exe -m ruff check backend
.\scripts\frontend.ps1 test
.\scripts\frontend.ps1 build
.\.venv\Scripts\python.exe scripts/run-auth-e2e.py
.\.venv\Scripts\python.exe scripts/run-auth-e2e.py --admin
.\.venv\Scripts\python.exe scripts/run-auth-e2e.py --supervision
.\.venv\Scripts\python.exe scripts/run-auth-e2e.py --responsive
.\.venv\Scripts\python.exe scripts/run-auth-e2e.py --text
.\.venv\Scripts\python.exe scripts/run-auth-e2e.py --url
.\scripts\e2e.ps1
.\.venv\Scripts\python.exe scripts/verify-demo-accounts.py
.\.venv\Scripts\python.exe scripts/verify-foundation.py
.\.venv\Scripts\python.exe scripts/verify-hu08-preservation.py
.\.venv\Scripts\python.exe scripts/verify-hu08-delivery.py
```

La captura de conservación `.local/hu08-preservation.json` pertenece a este entorno; en una instalación nueva debe capturarse con `--capture` antes de empezar modificaciones. No se distribuye la base ni secretos locales. La instalación desde cero mantiene los comandos del README/lock; no se necesitan nuevas dependencias de producción.

## Demostración ante el profesor

La aplicación principal conserva la política SSRF real. Para una demo estable sin depender de noticias públicas:

```powershell
.\.venv\Scripts\python.exe scripts/run-link-demo.py
```

Este proceso inicia **otra aplicación de prueba** en `http://127.0.0.1:5175/ingresar` (API 18082), con esquema `tp1_demo_hu08_<UUID>` propio. Copia las cuatro cuentas en memoria hacia ese esquema con hashes nuevos de las mismas contraseñas, sin cambiar claves/roles/relaciones de la aplicación principal. No se escribe otra lista de claves. La factory de pruebas exige `ENVIRONMENT=test` y search_path aislado exacto; se niega a utilizar el esquema principal. Solo el adaptador de esta factory mapea el hostname de fixture al servidor TLS local; la política de IP sigue comprobándose y producción nunca importa este adaptador.

1. Ingresar como Verificador con las credenciales del archivo privado existente `docs/local/ACCESOS_DEMO_LOCAL.txt` (no compartir ni incluir en capturas).
2. Nuevo análisis → Enlace. URL `https://article-hu08.example.org/article`.
3. Recuperar texto: se solicita realmente el servidor TLS controlado y se muestra contenido identificado «CONTENIDO CONTROLADO DE PRUEBA HU-08».
4. Revisar vista previa → Usar texto recuperado → Registrar enlace.
5. Abrir enlace registrado, comprobar URL, procedencia automática, texto y PENDING; recargar y comprobar que persiste.
6. Registrar otro contenido → Enlace, URL `https://article-hu08.example.org/403`.
7. Recuperar: mostrar fallo HTTP real. Pegar texto identificado de prueba y Registrar enlace. El detalle indica MANUAL y no afirma extracción automática.
8. Cerrar sesión. Probar acceso directo sin sesión/otro rol: rechazado.

Verificación auxiliar mientras la demo está abierta: `.\.venv\Scripts\python.exe scripts/verify-hu08-demo.py`. Añade dos registros de prueba **solo al esquema demo**, comprueba cuatro cuentas, TLS, fallback y lectura. `Ctrl+C` en el runner termina sus procesos y elimina exclusivamente su esquema efímero. La persistencia dura entre recargas mientras la demo sigue abierta; no se promete conservarla después de detener esta demostración temporal. La aplicación principal conserva sus registros entre reinicios.

En la aplicación principal (5173), usar una URL HTTPS pública autorizada. Su disponibilidad no está garantizada. El hostname `article-hu08.example.org` es exclusivo de la demostración; producción no lo transforma en acceso local. No se realizó ni se necesita prueba manual contra un periódico público para aprobar la suite.

## Límites y siguiente historia

HTML inicial/HTML malformado recuperable y texto plano son compatibles; no se garantiza extracción de artículo perfecto. Páginas con JavaScript, paywall, protección anti-bot, compresión obligatoria, charset incompatible, tamaño excesivo o certificados inválidos ofrecen fallback manual. No se fuerza acceso ni se clasifica falsedad/prioridad ante esos fallos.

La protección de aplicación asume DNS y enrutamiento del sistema confiables; un despliegue futuro debe acompañarla con política de egreso de red, HTTPS/Secure, secreto de firma externo y límites/cuotas compartidos entre réplicas. El límite de cuatro extracciones es por proceso. Un resolver OS bloqueado puede retener una de cuatro ranuras hasta terminar; las siguientes solicitudes fallan de forma controlada. No hay caché de páginas, OCR, archivos, IA ni edición/borrado de contenidos.

Antes de HU-09, leer sus criterios/Gherkin completos, delimitar formatos, límites de archivo y seguridad de almacenamiento/parseo, preservando texto y URL. No se habilita Archivo ni se comienza HU-09 sin nueva autorización.
