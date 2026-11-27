# Entrega HU-10 Registro de contexto del contenido

**HU-10 COMPLETA en el entorno local verificado.** Origen, autor, canal y motivo de revisión son opcionales, se guardan con Texto, Enlace y Archivo/imagen y se consultan desde PostgreSQL en el detalle privado, incluso tras recargar. No se infieren datos ausentes ni se interpreta el contexto mediante IA.

HU-06 continúa PARCIAL por Bandeja/Historial y acciones posteriores. HU-09 continúa PARCIAL exclusivamente por CA02, Azure Blob Storage cloud no verificado. HU-10 no cambia esas clasificaciones ni solicita recursos de pago. No se implementa HU-11.

## Revisión inicial y arquitectura

Se verificó Git limpio en `463287d`. Docker 28.1.1, PostgreSQL 17.11 y Azurite 3.37.0 estaban funcionando; API 18080 y Vite 5173 operativos, readiness correcto y revisión Alembic `0004_file_metadata`. La línea base completa pasó: 221 backend, 60 frontend y 76 Chromium, 357 pruebas; las cuatro cuentas fueron comprobadas en HTTP/navegador con sus claves y relaciones intactas antes de programar.

Se leyó completa HU-10, «Registro de contexto del contenido», con cuatro criterios y tres escenarios en el DOCX original. Descripción: «Como verificador, quiero añadir información de origen, autor, canal y motivo de revisión, para conservar contexto útil para la revisión periodística». Se revisaron Memoria, Capstone, arquitectura Content Intake/Repository, modelo Content/Analysis, prototipo Nuevo análisis y servicios reales HU-07/08/09. La matriz anterior al código se conserva en [PLAN_HU10.md](PLAN_HU10.md). Contexto permanece intacto.

El modelo ya incluía cuatro columnas Text nullable: `context_origin`, `context_author`, `context_channel`, `context_reason`. Sus significados corresponden a HU-10. **No fue necesaria migración ni tabla nueva**; la revisión sigue en 0004. Las pruebas de integración migran desde cero en esquemas aislados, y upgrade/check final no detecta diferencias. Los registros anteriores no se reescriben para inventar contexto.

Se reutilizan React 19.3.1, Vite 8.3.5, TypeScript 5.9.3, FastAPI 0.162.0, Python 3.12.4, Pydantic 2.14.2, SQLAlchemy 2.1.8, Alembic 1.20.1, psycopg 3.3.7, SDK Blob 12.31.1 y Playwright 1.56.1. Sin dependencias nuevas, herramientas globales ni cambios de configuración de Windows.

## Archivos y componentes

| Archivo | Cambio y responsabilidad |
|---|---|
| `backend/app/contents/context.py` | Modelo compartido de cuatro campos, límites, validación/canonicalización de ausencias y comparación idempotente |
| `backend/app/contents/schemas.py` | TextInput/UrlRegistration aceptan contexto; DTO devuelve cuatro columnas |
| `backend/app/contents/{service,router}.py` | Guardado/consulta TEXT/URL y comparación completa de reintentos |
| `backend/app/contents/{files,file_router}.py` | Contexto multipart validado antes de registrar, misma transacción/compensación y conflicto sin tocar blob válido |
| `frontend/src/ContentContextFields.tsx` | Componente común accesible, valores vacíos, contadores/errores y construcción de payload |
| `frontend/src/{TextRegistration,UrlRegistration,FileRegistration}.tsx` | Integración en tres formularios, conservación en errores, clave según contexto y reinicio solo por acción intencional |
| `frontend/src/ContentDetail.tsx`, `content-api.ts` | Información de contexto desde API, No especificado y tipos compatibles |
| `frontend/src/ui/ui.css` | Campo/grilla responsive, límites visuales y preservación de espacios/saltos en detalle |
| `backend/tests/test_content_context.py` | 70 pruebas nuevas de dominio/API/PG/Azurite/HTTP controlado y fallos SQL |
| `frontend/tests/ContentContext.test.tsx` | 14 pruebas unitarias de UI con dobles HTTP identificados |
| `tests/e2e/content-context.spec.ts`, `tests/playwright.context.config.ts` | 15 recorridos nuevos, cinco anchos, tres modalidades |
| `scripts/run-auth-e2e.py` | Opción --context, HTTP/TLS controlado, esquema y contenedor efímeros propios |
| `scripts/verify-hu10-{demo,preservation,delivery}.py` | Demostración principal real, conservación de datos y resumen/escaneo de secretos |
| `README.md`, `docs/ENTREGA_HU06.md` | Comandos, alcance y matriz vigente |
| `docs/evidencias/hu10-*`, `baseline-hu09/` | XML/JSON, diez capturas y originales de evidencias regeneradas |

Se mantienen frontend, backend, tests, scripts y documentación separados. No se crea otra pantalla, microservicio, cola, catálogo ni entidad para cuatro textos sencillos. El material ficticio HU-09 se reutiliza sin regenerarlo.

## Campos y contrato

| Campo API/SQL | Etiqueta | Límite Unicode | Decisión |
|---|---|---|---|
| context_origin | Origen | 1000 | Procedencia declarada, independiente de source_url/nombre de archivo |
| context_author | Autor | 300 | Autor declarado como texto; no asigna usuario ni supervisor |
| context_channel | Canal | 300 | Texto libre; sin catálogo inventado de plataformas |
| context_reason | Motivo de revisión | 2000 | Justificación breve; no es prompt ni sustituye contenido principal |

Todos son opcionales. Omitidos, null, cadena vacía o solo espacios Unicode se representan como null. Cualquier valor significativo conserva Unicode, espacios iniciales/finales y saltos de línea exactamente. No hay trim de los valores significativos ni normalización de tildes/caracteres. NUL, Unicode roto, tipos no textuales y excesos se rechazan con 422. Los máximos se aplican por caracteres Unicode, no por unidades UTF-16: emojis válidos no consumen dos posiciones. Una entrada de solo espacios que exceda el máximo también se rechaza antes de normalizarla.

Los límites cubren una descripción de procedencia, nombres/canales y una justificación de pocas líneas, evitando convertir metadatos en un segundo cuerpo documental. Son decisiones técnicas porque el backlog no fija números. Cuatro textareas con alturas adecuadas permiten conservar también saltos de línea en los valores declarados; no se presupone un catálogo ni un valor predeterminado.

| Operación | Ampliación compatible |
|---|---|
| `POST /api/v1/contents/text` | JSON existente + cuatro campos opcionales de contexto |
| `POST /api/v1/contents/url` | JSON existente de URL/texto/procedencia/comprobación + cuatro campos opcionales |
| `POST /api/v1/contents/file` | Multipart existente file/idempotency_key + `context_json` opcional, objeto JSON con esos cuatro campos |
| `GET /api/v1/contents/{content_id}` | Misma consulta privada, añade las cuatro columnas como string o null |

Ejemplo JSON de Texto (UUID debe generarse para cada intención nueva):

```json
{
  "raw_text": "TEXTO FICTICIO DE PRUEBA HU-10",
  "idempotency_key": "<UUID de la solicitud>",
  "context_origin": " Fuente ficticia declarada ",
  "context_author": null,
  "context_channel": null,
  "context_reason": "Revisión de prueba\nSin análisis de PLN"
}
```

Para archivos, `context_json` contiene el objeto de cuatro propiedades, serializado como JSON. Esto evita que el navegador transforme los saltos de línea de campos multipart simples a CRLF, y conserva exactamente el texto que React envía. No se persiste un JSON genérico: el backend decodifica con Pydantic, rechaza estructuras/tipos/campos extra y asigna las cuatro columnas independientes. El límite del sobre es 50 000 caracteres, suficiente para las cadenas válidas incluso escapadas; el límite efectivo de cada valor sigue siendo 1000/300/300/2000. El sobre multipart vigente de HU-09 mantiene su margen de 64 KiB. Clientes anteriores que omiten context_json funcionan con las cuatro columnas null.

La recuperación de URL sigue recibiendo solo source_url. No envía origen/autor/canal/motivo al sitio externo ni altera esos valores al recuperar/adoptar texto. El contexto no reemplaza la URL original, la procedencia MANUAL/AUTOMATIC ni la comprobación HMAC de extracción. La defensa SSRF, DNS fijado, TLS y redirecciones permanece sin cambios.

Para archivos, solo se modifica el contrato de metadatos: el binario, nombre/MIME, hash, estado/texto extraído y descarga conservan su significado. Se reutilizan validación, parser/OCR limitado y almacenamiento privado. No se regeneran PDFs, DOCX ni imágenes de prueba.

## Transacciones e idempotencia

Contenido, contexto y caso PENDING se guardan en la misma transacción SQL. El contexto no se escribe con una segunda petición que pueda dejar un registro parcialmente confirmado. Para archivos se conserva la subida/verificación previa y compensación de HU-09. Un error SQL de contexto produce fallo y rollback; se elimina solo el provisional propio cuando puede comprobarse ausencia de referencia, nunca un blob válido.

La equivalencia de la clave incluye ahora los cuatro valores normalizados, además de usuario, tipo, contenido, URL/procedencia o hash/nombre/MIME del archivo. Una petición idéntica devuelve el mismo caso con 200/replayed; una clave confirmada con contexto diferente devuelve **409**. No hay sobrescritura ni edición de contexto. Omisión/null/blanco equivalentes permiten reintentos compatibles de contenido sin contexto. La carrera concurrente devuelve un solo registro; la solicitud incompatible no gana permiso para modificarlo.

React conserva contenido, archivo seleccionado y contexto al fallar; el reintento sin cambios usa la misma clave. Si se modifican datos, cambia la clave y se trata como nueva intención. Un resultado de red incierto no autoriza sobrescribir el registro anterior. «Registrar otro…» inicia un formulario limpio; cambiar de pestaña conserva los formularios y sus contextos independientes. No se comparten automáticamente autores/orígenes entre fuentes.

La consulta conserva permisos: cookie HttpOnly revocable, Origin/CORS en mutaciones, identidad de sesión, control real del rol Verificador y propiedad en FastAPI, no-store y 404 genérico para otro Verificador. Supervisor/Administrador no ganan acceso editorial a contenidos ajenos. Autor es texto declarado, no un identificador de autenticación. No se concatenan valores en SQL, no se ejecuta HTML/JavaScript y React muestra el contexto escapado con saltos/espacios visibles. No se añade logging de metadatos ni interpretación mediante IA.

## Criterios originales y escenarios

| Criterio literal del DOCX | Implementación y evidencia | Estado |
|---|---|---|
| CA01 La vista Nuevo análisis ofrece campos identificados para origen, autor, canal y motivo. | Componente compartido en Texto/Enlace/Archivo, etiquetas, leyenda, opcionalidad, teclado y cinco anchos | CUMPLIDO |
| CA02 El verificador puede completar los campos disponibles sin que se inventen valores ausentes. | Contexto completo/parcial/ausente, null consistente, límites/Unicode y No especificado; sin autocompletar desde URL/archivo/cuenta | CUMPLIDO |
| CA03 El contexto registrado se conserva relacionado con el contenido y el análisis. | Cuatro columnas Content existentes + relación Analysis; SQL real, Azurite real, reintentos/concurrencia y rollback | CUMPLIDO |
| CA04 La vista de detalle permite consultar la información contextual guardada. | GET privado desde PostgreSQL; Información de contexto; recarga, historial sin datos y permisos | CUMPLIDO |

| Escenario original DADO / CUANDO / ENTONCES | Ejecución |
|---|---|
| E1 Contexto completo: he ingresado un texto o fuente / completo los datos de contexto y guardo / el caso muestra los valores registrados | Las tres modalidades, URL automática/manual, cuatro formatos de archivo en integración; Chromium recorre Texto/URL/PDF con datos reales |
| E2 Contexto parcial: solo conozco el origen y el motivo / guardo el contenido con esos campos / el sistema conserva lo ingresado y deja vacíos los demás | API/PG/UI y cinco anchos: origen/motivo reales, autor/canal null y No especificado; se comprueba también contexto totalmente ausente |
| E3 Consulta posterior: existe un análisis con contexto registrado / abro el detalle del análisis / visualizo el contexto asociado al contenido | Nueva conexión SQL, GET autenticado y recarga en Chromium; se verifica que no dependa del estado temporal de React |

No quedan criterios originales pendientes de HU-10. Esto no completa HU-06 ni el requisito cloud de HU-09.

## Pruebas y evidencia

**456 pruebas aprobadas: 291 backend, 74 frontend y 91 Chromium.** HU-10 añade 70 backend, 14 unitarias de UI y 15 E2E respecto de las 357 de línea base. No se suman ejecuciones repetidas. Los XML finales no tienen fallos ni omitidas. [Resumen verificable](evidencias/hu10-verificacion.json), [backend HU-10](evidencias/hu10-backend-tests.xml), [E2E HU-10](evidencias/hu10-e2e-tests.xml), [demostración principal](evidencias/hu10-demo-verification.json).

Backend verifica límites por campo, null/blancos, Unicode/emojis/saltos, HTML literal y texto parecido a SQL, tipos incorrectos, JSON multipart malformado/campos extra y máximo Unicode escapado. Integración real: texto con contexto completo/parcial/ausente, URL manual y automática mediante HTTP/TLS controlado, PDF/DOCX/JPG/PNG y archivo sin texto, nuevas conexiones SQL, descarga/hash de Azurite, comparación idempotente, intención nueva, carreras concurrentes, permisos y ausencia de cambio de propietario/jerarquía.

El rollback HU-10 se provoca con un CHECK real que falla en el esquema efímero de cada prueba, después de la subida del objeto cuando corresponde; se confirma que no se persiste el nuevo contenido/caso y que el anterior y su blob permanecen disponibles. Las pruebas de URL reutilizan el adaptador HTTP/TLS controlado identificado en HU-08, sin debilitar producción. Vitest utiliza dobles HTTP exclusivamente para comportamiento de UI, no como evidencia de persistencia.

Chromium realiza acciones reales a 360, 390, 768, 1280 y 1440 px: campos accesibles, teclado, menú móvil, completo/parcial/ausente, caída de red/reintento, doble clic, 200/409 en texto, adopción automática/fallback, detalle/recarga y descarga idéntica del PDF. La idempotencia/conflicto de archivo y la ausencia de blobs adicionales se comprueban además en integración real. Se revisaron las diez capturas, sin superposición ni desbordamiento horizontal.

Capturas: formulario Texto [390](evidencias/hu10-formulario-texto-390.png)/[1280](evidencias/hu10-formulario-texto-1280.png), detalle Texto [390](evidencias/hu10-detalle-texto-390.png)/[1280](evidencias/hu10-detalle-texto-1280.png), parcial [390](evidencias/hu10-contexto-parcial-390.png)/[1280](evidencias/hu10-contexto-parcial-1280.png), enlace [390](evidencias/hu10-detalle-enlace-390.png)/[1280](evidencias/hu10-detalle-enlace-1280.png), archivo [390](evidencias/hu10-detalle-archivo-390.png)/[1280](evidencias/hu10-detalle-archivo-1280.png).

Se conservan los warnings no bloqueantes anteriores de TestClient/httpx y del helper pypdf add_js utilizado para generar un fixture malicioso; no corresponden a una ejecución de JavaScript de producción. Se corrigió una opción de tipado del test de Testing Library y una observación de multipart no disponible en Playwright; los recorridos definitivos ejercitan solicitudes y descargas reales.

La comparación de conservación utiliza hashes de columnas originales y archivo privado: no cambia cuentas, contraseñas, roles, jerarquías ni contenidos preexistentes. Permite las nuevas altas ficticias de demostración. Los archivos HU-09 originales y las fuentes Contexto quedan intactos. Las evidencias anteriores regeneradas se copian desde `463287d` a `docs/evidencias/baseline-hu09/`; las entregas previas conservan sus resultados históricos. El verificador vigente es HU-10.

## Inicio y reproducción en Windows

```powershell
Set-Location 'C:\Users\PC\Desktop\TESIS APLICACION'
docker compose up -d --wait
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini upgrade head
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini check
# Backend, si no está ya operativo
.\.venv\Scripts\python.exe -m uvicorn app.main:create_app --factory --app-dir backend --host 127.0.0.1 --port 18080 --no-access-log
# Otra terminal frontend
.\scripts\frontend.ps1 dev
```

No hay nuevas dependencias. Aplicación principal `http://127.0.0.1:5173/ingresar`; readiness `http://127.0.0.1:18080/health/ready`. PostgreSQL 55432 y Azurite 10000. No duplicar servidores activos. Ctrl+C detiene cada servidor; `docker compose stop` conserva contenedores/volúmenes. No usar down -v ni volver a preparar las cuentas existentes.

La demo histórica HU-08 de 5175/18082 no se usa como aplicación HU-10: conserva un proceso de versión anterior. No se reiniciaron ni eliminaron sus recursos/datos. Para la sustentación utilice la aplicación principal y fallback manual; la extracción automática reproducible se comprueba en las suites aisladas con la factory de pruebas actual.

```powershell
.\.venv\Scripts\python.exe -m pytest -c backend/pyproject.toml backend/tests -q --junitxml=docs/evidencias/backend-tests.xml
.\.venv\Scripts\python.exe -m ruff check backend
.\scripts\frontend.ps1 test
.\scripts\frontend.ps1 build
# Ejecutar E2E secuencialmente: comparten 18081/5174 y bloqueo 18083
.\.venv\Scripts\python.exe scripts/run-auth-e2e.py
.\.venv\Scripts\python.exe scripts/run-auth-e2e.py --admin
.\.venv\Scripts\python.exe scripts/run-auth-e2e.py --supervision
.\.venv\Scripts\python.exe scripts/run-auth-e2e.py --responsive
.\.venv\Scripts\python.exe scripts/run-auth-e2e.py --text
.\.venv\Scripts\python.exe scripts/run-auth-e2e.py --url
.\.venv\Scripts\python.exe scripts/run-auth-e2e.py --file
.\.venv\Scripts\python.exe scripts/run-auth-e2e.py --context
.\scripts\e2e.ps1
.\.venv\Scripts\python.exe scripts/verify-demo-accounts.py
.\.venv\Scripts\python.exe scripts/verify-foundation.py
.\.venv\Scripts\python.exe scripts/verify-hu10-preservation.py
.\.venv\Scripts\python.exe scripts/verify-hu10-delivery.py
```

`--context` crea esquema PostgreSQL y contenedor privado propios, utiliza HTTP/TLS controlado con política SSRF vigente y elimina exclusivamente esos recursos de prueba al finalizar. No usa noticias públicas. La captura `.local/hu10-preservation.json` pertenece a este entorno; para otro entorno se genera con --capture antes de modificar datos, no se distribuye junto al repositorio.

## Guion del profesor

Entrar como Verificador con las credenciales privadas existentes; no mostrar el archivo `docs/local/ACCESOS_DEMO_LOCAL.txt` en capturas o grabaciones.

**A Texto completo:** Nuevo análisis → Texto. Pegar «TEXTO FICTICIO DE PRUEBA HU-10». Completar origen «Fuente ficticia», autor «Equipo de prueba», canal «Canal libre» y motivo «Comprobar conservación de contexto». Registrar → Abrir contenido registrado → Información de contexto. Recargar: se mantienen texto, cuatro valores y PENDING.

**B Enlace:** Nuevo análisis → Enlace. Como ejemplo estable de fallback, usar `https://ejemplo-hu10.invalid/fuente`, URL sintácticamente válida pero ficticia/no accesible. Recuperar informa el bloqueo/limitación, sin afirmar descarga exitosa. Pegar texto manual ficticio, completar el contexto y registrar. El detalle conserva URL original, procedencia MANUAL y los cuatro valores. Para una fuente HTTPS pública permitida, la adopción automática depende de su disponibilidad; no es necesaria para demostrar persistencia de contexto y no se garantiza compatibilidad con cualquier sitio.

**C Archivo:** Archivo/imagen → seleccionar `docs/material-prueba/hu09/prueba-texto.pdf` existente. Completar contexto y adjuntar/registrar. Mostrar extracción, Información de contexto, PENDING y metadatos; recargar y descargar el original. El contexto no cambia su hash. No manipular SQL ni objetos manualmente.

**D Opcional/parcial:** registrar un texto con los cuatro campos vacíos y ver No especificado; repetir con solo origen y motivo. Autor/canal permanecen null, sin valores inventados. Los nuevos envíos intencionales crean nuevos casos, sin editar el anterior.

Preparación/comprobación automatizada complementaria:

```powershell
.\.venv\Scripts\python.exe scripts/verify-hu10-demo.py
```

El script registra cinco casos ficticios identificados (A/B/C/D y parcial) mediante API principal con claves idempotentes estables; consulta los cuatro campos y relaciones desde una nueva sesión SQL y verifica el PDF contra Azurite/descarga. Repetir sin cambios recupera los mismos casos. No cambia registros anteriores ni claves/roles. `hu10-demo-verification.json` contiene enlaces privados a sus detalles y evidencia técnica sin contraseñas, cuerpo de documentos ni referencias internas de almacenamiento.

## Límites y siguiente historia

No hay edición de contexto posterior, borrador persistente entre sesiones, búsqueda/Bandeja/Historial ni verificación externa de la identidad del autor. Los metadatos son declaraciones del Verificador. Si se pierde la clave al cerrar/recargar el formulario y se registra de nuevo, se trata como otra intención; no hay deduplicación global por contenido. Se conserva la limitación de OCR Windows local y el estado Azure cloud pendiente de HU-09.

Para HU-11 se deben leer sus criterios/Gherkin completos y diseñar la codificación formal diferenciada de los UUID y código técnico actuales, preservando registros, relaciones e idempotencia. **No se implementa ni se comienza HU-11 en esta entrega.**
