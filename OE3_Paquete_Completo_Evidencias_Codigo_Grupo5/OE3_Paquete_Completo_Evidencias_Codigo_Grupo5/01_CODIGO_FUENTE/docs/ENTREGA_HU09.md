# Actualizacion vigente: cierre integral HU-01 a HU-15

**HU-09 sigue PARCIAL, CA02 pendiente.** El usuario confirmo que no existe Azure Storage. Adaptador y prueba aislada cloud preparados, sin crear recursos ni cambiar Azurite. Ver [configuracion minima revisable](AZURE_BLOB_HU09_PREPARADO.md).

[Cierre integral, matrices y evidencia vigente](CIERRE_INTEGRAL_HU01_HU15.md). Bateria: 892 aprobadas (542 backend, 164 frontend, 186 Chromium). Los informes siguientes conservan el alcance y resultados de su fecha.

## Documentacion historica conservada

# Entrega HU-09 Adjuntos documentales e imágenes

**Estado HU-09: PARCIAL.** PDF, DOCX, JPG/JPEG y PNG funcionan en la aplicación local: validación, almacenamiento privado real en Azurite, metadatos en PostgreSQL, extracción PDF/DOCX y OCR offline de imágenes, consulta y descarga autorizadas. **CA02 sigue parcial porque exige Azure Blob Storage cloud y solo se ha verificado Azurite.** No se usaron suscripción, recursos de pago ni credenciales cloud, y no se presentan pruebas locales como evidencia Azure.

HU-01 a HU-05 y HU-07/HU-08 conservan sus funciones. HU-06 sigue PARCIAL por Bandeja/Historial y acciones posteriores. No se implementaron HU-10, HU-11, Foundry, prioridades, scores, veredictos ni interpretaciones de contenido.

## Análisis previo

Se leyó completa HU-09 del DOCX original: «Como verificador, quiero adjuntar archivos PDF, DOCX, JPG o PNG a un caso, para incorporar contenido recibido en distintos formatos sin perder su referencia». Se revisaron cinco criterios, cuatro Gherkin, Memoria/Capstone, arquitectura React/FastAPI/PostgreSQL/Blob, modelo lógico Content/Analysis y el prototipo Nuevo análisis. La matriz inicial anterior al código está en [PLAN_HU09.md](PLAN_HU09.md).

Git estaba limpio en `5714873`/`a086c8a`. La línea base pasó con 176 backend, 51 frontend y 66 Chromium: 293 pruebas, compilación y cuatro cuentas. Se reutilizaron PostgreSQL/Azurite y los servidores existentes; los puertos de la demo HU-08 se mantuvieron separados. Los documentos de Contexto no se modificaron.

Decisiones no fijadas por el backlog:

- Tamaño configurable, por defecto **10 MiB**, admitiendo configuración de 1 KiB a 20 MiB. El DOCX no establece un número. Un archivo por caso, conforme al modelo existente; no se inventa una gestión de múltiples adjuntos.
- Una única confirmación «Adjuntar y registrar caso» valida, extrae, almacena/verifica y confirma la transacción. La vista previa revisable se muestra después del registro. No se añade edición ni entrada manual de extracción, porque HU-09 no las requiere.
- Un archivo estructuralmente válido sin texto, o con extracción fallida, se conserva con su estado real y caso PENDING. Un archivo corrupto, activo o fuera de límites se rechaza y no se almacena. Extraer texto no ejecuta PLN.
- JPEG se admite como alias de JPG, conservando MIME detectado image/jpeg.

## Tecnologías y archivos

Se mantienen Python 3.12.4, FastAPI 0.162.0, SQLAlchemy 2.1.8, Alembic 1.20.1, psycopg 3.3.7, PostgreSQL 17.11, React 19.3.1, Vite 8.3.5, TypeScript 5.9.3, Node 24.22.1 y Playwright 1.56.1. Azurite 3.37.0, SDK oficial azure-storage-blob 12.31.1/API 2026-06-06. Nuevas dependencias del entorno local del proyecto: pypdf 6.21.4, Pillow 13.0.0, python-multipart 0.0.33 y defusedxml 0.7.1. Lock y pyproject actualizados. Azure SDK pasa de dependencia de pruebas a dependencia de aplicación. No se instaló herramienta global ni se modificó configuración de Windows.

| Archivo creado o modificado | Responsabilidad |
|---|---|
| `backend/app/contents/file_router.py` | Opciones, carga multipart y descarga autenticada |
| `backend/app/contents/files.py` | Nombre/MIME, propiedad, transacción, idempotencia y compensación |
| `backend/app/contents/storage.py` | Adaptador SDK Azure/Azurite, contenedor privado, subida y lectura SHA-256 |
| `backend/app/contents/file_worker.py` | Validación estructural y extracción no confiable en proceso hijo |
| `backend/app/contents/file_limits.py` | Concurrencia, Job Object Windows, límites Unix y timeout |
| `backend/app/contents/windows_ocr.ps1` | OCR offline Windows Media OCR, sin comandos provenientes del documento |
| `backend/app/contents/{service,schemas,limits}.py` | DTO común, consulta FILE/IMAGE y límite de transporte específico |
| `backend/app/{models,main}.py`, `core/config.py` | Dos campos nuevos, inicialización, configuración y readiness |
| `backend/migrations/versions/0004_file_metadata.py` | Hash y mensaje de extracción, migración aditiva |
| `backend/pyproject.toml`, `requirements.lock` | Dependencias y empaquetado del adaptador PS1 |
| `frontend/src/FileRegistration.tsx` | Selector, formatos/límite reales, estados, reintento y confirmación |
| `frontend/src/{TextRegistration,ContentDetail}.tsx` | Tercera modalidad y detalle/descarga; conserva Texto y Enlace |
| `frontend/src/{auth-api,content-api,file-api}.ts` | Multipart sin Content-Type JSON, DTO y descarga segura |
| `backend/tests/test_file_content.py` | 45 pruebas nuevas, servicios reales y fallos controlados identificados |
| `frontend/tests/FileRegistration.test.tsx` | 9 pruebas UI con dobles HTTP, sin afirmación de persistencia |
| `tests/e2e/file-content.spec.ts`, `tests/playwright.file.config.ts` | 10 recorridos Chromium, cinco anchos |
| `scripts/run-auth-e2e.py` | Opción `--file`, esquema y contenedor efímeros propios |
| `scripts/cleanup-hu09-orphans.py` | Limpieza conservadora propia, consulta por defecto y eliminación explícita |
| `scripts/generate-hu09-samples.py`, `requirements-material.txt` | Material original ficticio reproducible, autoría separada de producción |
| `scripts/verify-hu09-{demo,preservation,delivery}.py` | Prueba principal, conservación y resumen/secretos |
| `scripts/verify-foundation.py`, `backend/tests/test_persistence.py` | Nueva revisión Alembic esperada y comprobaciones anteriores conservadas |
| `frontend/tests/responsive.test.tsx` | Archivo/imagen habilitado |
| `.env.example`, `.gitignore`, README y `docs/ENTREGA_HU06.md` | Configuración, exclusiones e instrucciones/matriz vigentes |
| `docs/material-prueba/hu09/`, `docs/evidencias/hu09-*` | Material, XML, JSON y capturas; sin claves privadas |

Se conserva la separación `frontend/`, `backend/`, `tests/`, `scripts/`, `docs/` y `Contexto/`. No se introducen microservicios ni colas.

## API y modelo de datos

| Endpoint | Contrato |
|---|---|
| `GET /api/v1/contents/file-options` | Verificador autenticado; extensiones y max_bytes configurados |
| `POST /api/v1/contents/file` | Multipart `file` + UUID `idempotency_key`; 201 nuevo, 200 reintento equivalente, 409 clave incompatible, 413 tamaño, 415 tipo/MIME, 422 validación, 503 operación no confirmada |
| `GET /api/v1/contents/{content_id}` | Consulta propia ampliada a TEXT/URL/FILE/IMAGE; metadatos y texto/estado, sin referencia interna del objeto |
| `GET /api/v1/contents/{content_id}/file` | Descarga del original solo para su Verificador creador, con sesión activa |

Todas las mutaciones conservan Origin/CORS y cookie HttpOnly; respuestas `no-store`. El propietario proviene de la sesión. Se vuelve a comprobar/bloquear el usuario durante la escritura. Otro Verificador recibe 404; Supervisor/Administrador 403; sin sesión 401. No se exponen contenedores, cadena de conexión, rutas temporales, SAS ni direcciones públicas.

Se reutilizan `Content.storage_uri`, `mime_type`, `original_filename`, `size_bytes`, `extracted_text`, `text_origin`, `extraction_status`, usuario y fecha. `raw_text` de FILE/IMAGE queda null en SQL: el binario vive en objetos y el texto recuperado en extracted_text. El DTO conserva compatibilidad con TEXT/URL. Se agregan `file_sha256 VARCHAR(64)` nullable con CHECK hexadecimal y `extraction_message VARCHAR(240)` nullable. `0004_file_metadata` es aditiva y no reescribe valores existentes. `alembic upgrade head/check` contra PostgreSQL real, sin diferencias pendientes.

`Analysis` se crea con UUID, código técnico interno y estado PENDING. No es el código periodístico formal de HU-11. No hay score, prioridad, modelo ni ejecución de PLN. El detalle sin texto explica que no hay contenido preparado para analizar, incluso al continuar a Procesamiento.

## Almacenamiento y consistencia

El SDK oficial usa `BLOB_CONNECTION_STRING` para Azure o, en desarrollo/pruebas, `AZURITE_CONNECTION_STRING`. Los secretos permanecen en entorno/archivo privado excluido. En producción no se recurre a Azurite y una conexión de objetos configurada debe usar HTTPS. `BLOB_CONTAINER` por defecto `tp1-uploads`; creación privada y comprobación de acceso privado antes de operar. No se cambia a público un contenedor existente; se rechaza uno con acceso público.

Los nombres de objeto son `hu09/<UUID>`; el nombre original del usuario nunca es una ruta. La referencia opaca interna `blob://<UUID>` permite cambiar configuración cloud sin guardar secretos/endpoints en los registros. `overwrite=False` y BlockBlob evitan sobrescribir objetos previos. Se verifica el tamaño y se descarga realmente el objeto para calcular SHA-256 antes del commit. La descarga autorizada vuelve a comprobar integridad y envía attachment, application/octet-stream, nosniff y CSP sandbox. El navegador no ejecuta el contenido en una vista previa HTML.

La misma clave se serializa con bloqueo asesor transaccional PostgreSQL y UNIQUE existente. Un reintento exige mismo propietario, nombre, MIME y hash. No vuelve a crear ni borrar el objeto confirmado. Un fallo durante subida/SQL provoca rollback y una compensación que vuelve a consultar PostgreSQL bajo el mismo bloqueo: solo elimina el objeto provisional propio si no hay referencia, su nonce/ámbito coinciden y su ETag no cambió. Un commit puede haber tenido éxito aunque falle su confirmación: la comprobación evita borrar ese archivo válido. Si no es posible comprobar ausencia por caída SQL, se conserva el objeto para limpieza posterior.

Los nuevos objetos llevan metadatos de operación y ámbito de base/configuración, sin contraseñas. La limpieza solo considera el prefijo HU-09, su ámbito, su marca/nonce y una antigüedad superior a 24 horas; debe obtener bloqueo sin competir con una carga activa y comprobar que no existe referencia. Objetos antiguos sin estas marcas, objetos de otros ámbitos y archivos referenciados quedan intactos. Esto cubre caídas abruptas sin añadir servicio permanente.

```powershell
# Solo informa; no elimina
.\.venv\Scripts\python.exe scripts/cleanup-hu09-orphans.py
# Mantenimiento explícito: exclusivamente huérfanos propios verificados >24 horas
.\.venv\Scripts\python.exe scripts/cleanup-hu09-orphans.py --apply
```

En esta entrega se ejecutó la consulta, no una eliminación masiva. Los tests eliminaron únicamente sus propios objetos/contenedores y esquemas efímeros. La compensación real se ejercitó con fallos controlados.

## Seguridad y extracción

- Nombre: hasta 180 caracteres y 512 bytes UTF-8; sin rutas, dos puntos, caracteres de control/bidi ni Unicode inválido. Los caracteres normales Unicode y comillas se conservan como metadatos, no como rutas/comandos.
- Tipo: extensión permitida, MIME coherente y firma/estructura real. Un MIME vacío o genérico no prueba nada: igualmente se inspecciona el formato. PDF debe comenzar por %PDF y parsearse; DOCX debe ser OOXML de Word sin macros, no cualquier ZIP; imágenes deben ser JPEG/PNG verificadas por Pillow.
- Transporte: bytes máximos más 64 KiB de envoltura multipart; control con y sin Content-Length antes de parsing, y comprobación por bloques de 64 KiB del archivo. Dos cargas simultáneas por proceso y 30 segundos para recibir cuerpo. Se conserva el límite anterior de 1 500 000 bytes en Texto/Enlace.
- Parser: máximo dos procesos simultáneos, 15 s de plazo; Windows Job Object limita 384 MiB por proceso, 512 MiB por job, tres procesos y ocho segundos CPU de job. Cerrar el job mata descendientes OCR. Unix aplica RLIMIT_AS/CPU desde el proceso ya ejecutado, sin preexec_fn en el servidor multihilo; esta rama está preparada pero no se presenta como despliegue Linux verificado.
- PDF: pypdf, hasta 50 páginas, 20 MiB de streams expandidos y 100 000 caracteres de texto. Parser estricto, inspección acotada de objetos/recursión y rechazo de JavaScript, acciones automáticas, Launch, adjuntos internos y otras estructuras activas. No se ejecuta JavaScript ni se solicita una contraseña para documentos cifrados. Un PDF cifrado conserva su archivo con FAILED y mensaje específico. Un PDF sin texto seleccionable puede ser escaneado; no se lo describe como vacío. No se implementa OCR PDF.
- DOCX: hasta 500 entradas, nombres únicos, sin traversal/cifrado/macros/ActiveX/embeddings/relaciones externas/campos vinculados. Límite 20 MiB expandidos, 8 MiB por entrada y ratio máximo 100; lectura ZIP/XML sin extraer rutas. XML con DTD/entidades externas prohibidos (defusedxml). Se recuperan párrafos y celdas de tablas en orden documental. No se ejecutan campos, macros ni recursos secundarios.
- JPG/PNG: firma/decodificación verificadas, una sola imagen, máximo 4 millones de píxeles y 4000 px por lado. DecompressionBombWarning se trata como error; no se desactiva la defensa Pillow. La copia de trabajo RGB sin metadatos vive en un directorio temporal propio y se elimina; el original permanece intacto en objetos.
- OCR: adaptador offline a Windows.Media.Ocr mediante PowerShell sin perfil, ruta por stdin y sin interpolación en comandos. El entorno tiene reconocedores españoles/ingleses; JPG y PNG con texto y blanco se probaron realmente. Máximo diez segundos de OCR, dentro del proceso/job supervisado. Windows puede administrar internamente servicios propios del motor; los límites del job se aplican a nuestros procesos y descendientes, y la imagen enviada queda acotada. No se instaló Tesseract ni se utilizó OCR cloud o un modelo de desinformación. En otro host sin este motor la imagen válida queda FAILED con mensaje veraz; hay que verificar un adaptador OCR del destino antes de afirmar compatibilidad cloud.
- Salida: READY entrega texto, NO_TEXT informa ausencia comprobada, FAILED informa extracción fallida y conserva el adjunto. Un error de validación/recurso rechaza el archivo; no se registra como texto vacío exitoso. No se almacena una extracción recortada presentada como completa. El texto se muestra escapado por React.

No hay antivirus implementado ni certificación de ausencia de malware. Los límites y rechazos son defensas proporcionales, no una garantía de inocuidad. Para producción evaluar escaneo/quarantena, aislamiento de red y cuotas compartidas. No se registran documentos completos, claves ni trazas internas en respuestas. Los servidores de verificación se inician sin access-log. No se interpreta contenido como instrucciones.

Referencias técnicas primarias: [SDK BlobClient](https://learn.microsoft.com/en-us/python/api/azure-storage-blob/azure.storage.blob.blobclient), [seguridad Pillow](https://pillow.readthedocs.io/en/stable/handbook/security.html), [pypdf y extracción](https://pypdf.readthedocs.io/en/stable/user/extract-text.html), [Windows OCR](https://learn.microsoft.com/en-us/uwp/api/windows.media.ocr.ocrengine). Las limitaciones de ejecución de OCR en otro entorno no se deducen de una prueba local.

## Matriz original y Gherkin

| Criterio literal | Resultado y evidencia | Estado |
|---|---|---|
| CA01 El formulario acepta únicamente PDF, DOCX, JPG y PNG, dentro del límite de tamaño configurado. | UI obtiene límite API, servidor verifica bytes/tipo/estructura; cuatro formatos reales y rechazos | CUMPLIDO local |
| CA02 Los archivos admitidos se guardan en Azure Blob Storage y se registra su referencia y metadatos en PostgreSQL. | Azurite real, SDK oficial, SQL real y descargas idénticas; integración configurable. Falta cuenta/contenedor Azure cloud y repetir subida/descarga/privacidad en ese servicio | **PARCIAL** |
| CA03 El sistema prepara o extrae texto cuando el formato y el contenido lo permiten. | PDF seleccionable, DOCX párrafos/tabla y OCR real JPG/PNG; vista previa/detalle. PDF escaneado se informa sin texto seleccionable | CUMPLIDO en entorno Windows verificado |
| CA04 Si un archivo no contiene texto utilizable o la extracción falla, se informa el estado sin inventar contenido. | NO_TEXT y FAILED distinguidos, PDF sin texto/escaneado/cifrado, imagen blanca y limitación al continuar; sin IA/PLN | CUMPLIDO local |
| CA05 Un archivo de tipo no admitido o demasiado grande se rechaza con un mensaje claro. | Validaciones UI/API, 413/415/422, archivos vacíos/corruptos/maliciosos y límites de transporte | CUMPLIDO local |

| Escenario original DADO / CUANDO / ENTONCES | Ejecución y límite |
|---|---|
| E1 Documento admitido: selecciono un archivo PDF o DOCX válido / confirmo el adjunto / el archivo se almacena y el contenido conserva su referencia | Ambos formatos en API, SQL/Azurite y Chromium, detalle/recarga/descarga/hash. Almacenamiento verificado local; alcance Azure de CA02 pendiente |
| E2 Imagen admitida: selecciono un archivo JPG o PNG válido / confirmo el adjunto / se guarda la referencia y se informa si existe texto utilizable para analizar | Ambos formatos reales, OCR READY con texto, imagen blanca NO_TEXT; sin interpretaciones |
| E3 Archivo incompatible: selecciono un archivo de un tipo no autorizado / intento adjuntarlo / el sistema rechaza el archivo e indica los tipos permitidos | TXT en UI/Chromium y firmas/MIME falsos en API; no se almacena |
| E4 Archivo sin texto legible: adjunto un archivo permitido del que no se puede extraer texto / solicito continuar con el análisis / el sistema informa la limitación y no presenta una interpretación inventada | PDF sin texto y detalle/procesamiento con limitación y PENDING; no se genera texto ni clasificación |

## Pruebas y evidencias

Verificación final prevista y comprobada por los XML: **357 pruebas aprobadas** (221 backend, 60 frontend, 76 Chromium), sin fallos ni omitidas en la entrega. Son 45 backend, nueve UI y diez Chromium nuevos respecto de las 293 de línea base. La cuenta no suma ejecuciones repetidas. [Resumen verificable](evidencias/hu09-verificacion.json), [backend específico](evidencias/hu09-backend-tests.xml), [Chromium](evidencias/hu09-e2e-tests.xml), [demostración en aplicación principal](evidencias/hu09-demo-verification.json).

Backend usa esquemas PostgreSQL y contenedores Azurite privados propios: subida/lectura binaria, hash/propiedades, anonimato rechazado, consulta nueva conexión, cuatro formatos, vacío/tamaño/extensión/MIME/firma/corrupción, PDF sin texto/escaneado/cifrado, DOCX tabla, OCR real con/sin texto, propiedad/Origin/roles, nombres Unicode/traversal, concurrencia/idempotencia, ZIP bomb, XML entidad, contenido activo, exceso de páginas/dimensiones y timeout. Un worker controlado intenta una asignación real de 512 MiB y comprueba MemoryError bajo el límite OS de producción.

Los fallos de subida después de una operación real, flush SQL y confirmación perdida tras un commit real se inyectan con dobles/monkeypatch identificados. Las escrituras/lecturas restantes usan SDK/PG reales. Se verifica que el archivo anterior y el registro confirmado sobreviven, y que el provisional propio se elimina cuando se puede comprobar la ausencia de referencia. Los dobles HTTP de Vitest solo acreditan interacción, no persistencia.

Chromium usa servicios reales en 360/390/768/1280/1440 px: selector, los cuatro formatos, extracción/OCR, confirmación, detalle, recarga, descarga por UI y bytes idénticos; incompatible, ausencia de texto, red offline/reintento, menú móvil y permisos de sesión/rol/propiedad. Las capturas de escritorio y móvil se revisaron; sin desbordamiento horizontal. Se conservan las pruebas anteriores de texto, enlaces/SSRF, autenticación, roles y jerarquía.

Capturas: confirmación [390](evidencias/hu09-confirmacion-390.png)/[1280](evidencias/hu09-confirmacion-1280.png), detalle [390](evidencias/hu09-detalle-390.png)/[1280](evidencias/hu09-detalle-1280.png), OCR [390](evidencias/hu09-ocr-390.png)/[1280](evidencias/hu09-ocr-1280.png), sin texto [390](evidencias/hu09-sin-texto-390.png)/[1280](evidencias/hu09-sin-texto-1280.png), rechazo [390](evidencias/hu09-rechazo-390.png)/[1280](evidencias/hu09-rechazo-1280.png).

Dos avisos no bloqueantes de dependencias: deprecación FastAPI/Starlette TestClient con httpx (ya existente) y helper pypdf add_js usado exclusivamente para construir el fixture malicioso. El parser de producción no invoca ese helper. Se corrigieron expectativas del test UI por separador decimal de es-PE y el punto de inyección de flush para simular el fallo después de subir, sin alterar el comportamiento correcto para que pasaran.

## Arranque Windows y comprobaciones

```powershell
Set-Location 'C:\Users\PC\Desktop\TESIS APLICACION'
# Actualizar dependencias solo dentro del proyecto existente
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.lock
.\.venv\Scripts\python.exe -m pip install --no-deps -e backend
docker compose up -d --wait
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini upgrade head
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini check
# Terminal backend, si no está ya operativo
.\.venv\Scripts\python.exe -m uvicorn app.main:create_app --factory --app-dir backend --host 127.0.0.1 --port 18080 --no-access-log
# Otra terminal frontend
.\scripts\frontend.ps1 dev
```

Aplicación principal `http://127.0.0.1:5173/ingresar`, readiness `http://127.0.0.1:18080/health/ready`, PostgreSQL 55432, Azurite 10000. La demo HU-08 usa otros puertos y no acredita HU-09: utilice la aplicación principal. No se regeneran claves ni se ejecuta setup de cuentas. Detener servidores con Ctrl+C en sus terminales y contenedores con `docker compose stop`, conservando datos. No usar down -v.

```powershell
.\.venv\Scripts\python.exe -m pytest -c backend/pyproject.toml backend/tests -q --junitxml=docs/evidencias/backend-tests.xml
.\.venv\Scripts\python.exe -m ruff check backend
.\scripts\frontend.ps1 test
.\scripts\frontend.ps1 build
# Secuenciales: usan 18081/5174 y bloqueo 18083
.\.venv\Scripts\python.exe scripts/run-auth-e2e.py
.\.venv\Scripts\python.exe scripts/run-auth-e2e.py --admin
.\.venv\Scripts\python.exe scripts/run-auth-e2e.py --supervision
.\.venv\Scripts\python.exe scripts/run-auth-e2e.py --responsive
.\.venv\Scripts\python.exe scripts/run-auth-e2e.py --text
.\.venv\Scripts\python.exe scripts/run-auth-e2e.py --url
.\.venv\Scripts\python.exe scripts/run-auth-e2e.py --file
.\scripts\e2e.ps1
.\.venv\Scripts\python.exe scripts/verify-demo-accounts.py
.\.venv\Scripts\python.exe scripts/verify-foundation.py
.\.venv\Scripts\python.exe scripts/verify-hu09-preservation.py
.\.venv\Scripts\python.exe scripts/verify-hu09-delivery.py
```

La preservación compara hashes de todas las columnas originales y del archivo privado, permite altas nuevas y exige conservar valores previos. La captura privada `.local/hu09-preservation.json` pertenece a este entorno; en otro proyecto se genera con --capture antes de comenzar cambios, no se copia una línea base ajena. Evidencias anteriores regeneradas se conservan desde `5714873` en `docs/evidencias/baseline-hu08/`, además de la carpeta histórica HU-07.

## Demostración ante el profesor

Material listo en [material-prueba/hu09](material-prueba/hu09/README.md): PDF seleccionable, DOCX con tabla, JPG/PNG con texto, PDF sin texto, PDF escaneado, PNG blanco y TXT incompatible. Es original y ficticio. El DOCX se renderizó e inspeccionó usando Word instalado después de detectar ausencia de LibreOffice en render_docx.py; los PDFs se renderizaron con PDFium y se revisaron. No fue necesario instalar herramientas globales. Los intermedios quedan en .local, no se entregan como documentos nuevos.

1. Abrir 5173/ingresar y entrar como Verificador con la clave del archivo privado existente `docs/local/ACCESOS_DEMO_LOCAL.txt`. No mostrarlo en grabaciones/capturas.
2. Nuevo análisis → Archivo / imagen → seleccionar prueba-texto.pdf. Confirmar «Adjuntar y registrar caso».
3. Mostrar confirmación y texto extraído, abrir detalle, comprobar nombre/tamaño/estado PENDING. Recargar y descargar el original.
4. Repetir con prueba-parrafos-tabla.docx: mostrar párrafos y valores de tabla recuperados.
5. Repetir con JPG y PNG: OCR ejecutado realmente; revisar posibles errores. No presentarlo como análisis de desinformación.
6. Adjuntar PDF sin texto o PNG blanco: mostrar estado NO_TEXT y que el archivo sigue descargable. Continuar al procesamiento: no hay texto para analizar ni interpretación inventada.
7. Seleccionar TXT incompatible y confirmar: rechazo con formatos admitidos. Una extensión PDF falsa también se rechaza desde el servidor.
8. Cerrar sesión y demostrar que no se puede descargar sin sesión/desde otro rol.

Comprobación complementaria sin manipular SQL/objetos manualmente:

```powershell
.\.venv\Scripts\python.exe scripts/verify-hu09-demo.py
```

El script entra por la API principal con la cuenta existente, prepara seis casos ficticios mediante claves idempotentes derivadas del usuario/archivo/hash y verifica PostgreSQL, SDK Azurite y descarga. No cambia claves, roles, jerarquía ni registros previos. Repetir con los mismos binarios no duplica casos. El JSON de evidencia contiene UUID/enlaces privados de detalle y hashes de fixtures, sin cadena de conexión ni contraseñas. Estos registros nuevos se identifican como material de prueba; no se eliminan al terminar la exposición.

## Pendientes y siguiente historia

Para cerrar **CA02**: disponer de suscripción/cuenta Azure autorizadas, contenedor privado y configuración segura HTTPS; ejecutar contra Azure real subida, propiedades, lectura/hash, descarga autorizada, rechazo anónimo y compensación. Repetir las pruebas pertinentes en recursos aislados de cloud sin eliminar documentos válidos. No se ha contratado ni solicitado ningún recurso de pago.

Para despliegue futuro revisar disponibilidad/licencia del OCR del host destino o implementar otro adaptador limitado y verificarlo; no se afirma que Windows OCR esté disponible en Azure. Los límites concurrentes son por proceso, sin cuotas distribuidas. Los controles de contenido no sustituyen antivirus/quarantena. No hay recuperación de borradores tras cerrar completamente el navegador; perder la clave idempotente inicia otra acción. No hay gestión de adjuntos múltiples/edición/borrado ni Bandeja/Historial.

HU-06 mantiene sus pendientes originales. Antes de HU-10 se deben leer completos sus criterios/Gherkin y definir cómo se relacionan con Content y los metadatos existentes, conservando estas regresiones. **No se inicia HU-10 automáticamente.**
