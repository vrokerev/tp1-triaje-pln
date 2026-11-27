# Cierre integral HU-01 a HU-15

Fecha: 6 de noviembre de 2026, America/Bogota. Base `def3102`; línea base 844 pruebas. El plan previo está en [PLAN_CIERRE_INTEGRAL_HU01_HU15.md](PLAN_CIERRE_INTEGRAL_HU01_HU15.md). Este incremento conserva arquitectura modular React/FastAPI/PostgreSQL y SDK Azure existentes, sin dependencias nuevas, microservicios ni cambios globales de Windows.

## Estado y resultado

Estado anterior: 13 completas, HU-06 y HU-09 parciales. **Estado final: 14/15 COMPLETADAS; HU-09 PARCIAL.** HU-06 cumple sus cuatro criterios y tres escenarios con Bandeja e Historial reales y sus pruebas especificas. HU-09 conserva CA02 pendiente porque el titular confirmó que no existe Storage. El prompt v2 está corregido y probado offline; la prueba adicional del deployment requiere nueva autorización explícita. HU-12 mantiene su cierre auténtico anterior. No se declara 15/15 ni se implementa HU-16.

**892 pruebas aprobadas: 542 backend, 164 frontend, 186 Chromium; TypeScript/Vite y Ruff aprobados.** La clasificación final y los conteos se contrastan con `evidencias/integral-final-verification.json` al terminar las baterías. Las entregas históricas se conservan; las evidencias raíz de `def3102` están archivadas byte por byte en `evidencias/baseline-foundry-real`.

## Reinicio, problemas y correcciones

Tras reiniciar el equipo no había motor Docker ni servidores activos. Se inició Docker Desktop y se levantaron los contenedores existentes sin eliminar volúmenes; PostgreSQL/Azurite respondieron. Se recuperaron backend 18080, frontend 5173 y demo 18084/5176. Alembic continúa en `0008_indicator_order`; `alembic check` no detectó operaciones nuevas. La batería inicial del backend repitió las 514 pruebas originales, todas aprobadas.

La API key de Foundry sigue configurada solo en `.env` privado. El GET autenticado de metadatos del modelo devolvió HTTP 200 después del reinicio; la misma consulta sin credencial recibió 401. No hubo inferencia. No se imprimió la clave ni se utilizó como credencial Storage. Evidencia: `integral-reboot-preflight.json`.

La respuesta auténtica anterior comienza «Parece que has proporcionado un objeto con campos de contexto» y sigue en lenguaje natural pidiendo detalles. No es JSON, terminó por `stop` y fue seleccionada del campo correcto `choices[0].message.content`. La plantilla v1 enviaba dos mensajes user consecutivos, el último exclusivamente con contexto. Es una explicación plausible del foco de la respuesta, no una causa interna demostrada ni evidencia de falta de soporte SYSTEM. El original de AN-000000000016 no se editó.

## Prompt tp1-triage-v2

`backend/app/inference/prompt_v1.py` conserva v1 completa y su SHA-256 `098c9bae83cb78efb8f6474be32738a586cd2499cc28ccabc49fc29f67a1b26d`. `prompt.py` define v2: un SYSTEM con objetivo y contrato inequívocos y **un solo user** con texto y contexto como datos JSON separados. No pide conversación ni información adicional; obliga a expresar limitaciones dentro de explanation y mantener la decisión humana.

Se explicitan exactamente priority_level LOW/MEDIUM/HIGH; priority_score entero 0..100; indicators 0..20, tipo no vacío hasta 100 caracteres, severidad válida y evidencia literal hasta 4000; explanation no vacía hasta 2000. Se prohíben Markdown, fences, prosa adicional, veredictos y órdenes del material. Se recomienda una salida breve, sin inventar evidencia cuando no hay indicadores pertinentes. Versión y hash del SYSTEM se persisten por solicitud como antes; el contenido y contexto tienen hash de entrada separado.

Alternativas investigadas: `json_object` garantiza sintaxis cuando el modelo lo soporta; `json_schema`/Structured Outputs exige soporte específico. El catálogo confirma Chat Completions, pero ni metadatos actuales ni documentación consultada acreditan esas opciones para este deployment Phi concreto. Por ello no se fuerzan parámetros ni se asume compatibilidad GPT. Se mantiene REST/httpx, TLS y límites existentes. La validación HU-13 **no se modificó**.

Fuentes: [catálogo Phi](https://ai.azure.com/catalog/models/Phi-4-mini-instruct), [model card de Microsoft](https://huggingface.co/microsoft/Phi-4-mini-instruct), [JSON mode](https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/json-mode), [Structured Outputs y modelos compatibles](https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/structured-outputs). Diagnóstico y hashes: `integral-prompt-diagnostic.json`.

Pruebas locales: texto/contexto juntos; Unicode y órdenes maliciosas conservados como datos; tres prioridades; 0/50/100; indicadores presentes/ausentes; evidencia literal; rechazo de lenguaje natural, JSON roto, fences Markdown, evidencia inventada y score inválido. Los dobles HTTP certifican integración/validación, **no comportamiento del deployment auténtico**.

## Presupuesto adicional y Foundry auténtico

El ledger anterior `.local/foundry-real-budget.json` se conserva byte por byte con sus dos intentos. `foundry_additional_budget=tp1-triage-v2` selecciona un ledger independiente `.local/foundry-additional-tp1-triage-v2.json`, con máximo **un intento** y aprobación adicional separada desactivada por defecto. Cada intento se reserva antes de enviar; los errores/timeouts no devuelven presupuesto ni provocan reintentos. Las suites desactivan ambas aprobaciones y el endpoint real.

La puerta sigue siendo `scripts/verify-hu12-cloud.py`: la opción `--prompt-v2` sin autorización no infiere. Con `--execute-authorized-inference` exige aprobación adicional en el proceso y emplea el mismo driver Chromium sobre la principal, con un manifiesto separado, un caso ficticio nuevo y capturas con prefijo integral. Nunca reutiliza ni repara el caso 16. La clave no se pasa al proceso de Chromium. La evidencia conservará versión/hash, modelo reportado, request ID, tokens y hash original, normalización y consulta desde conexión nueva. Un INVALID futuro seguirá conservándose sin score.

Estimación conservadora para una llamada con techo local de contexto 8192 y salida 768: inferior a USD 0.001 con la referencia pública anterior de USD 0.075/millón entrada y USD 0.30/millón salida; no es factura ni cuota efectiva. La solicitud adicional al titular exige confirmar permiso y cuota. [Tarifas Microsoft](https://azure.microsoft.com/en-us/pricing/details/ai-foundry-models/microsoft/). Ver `integral-foundry-v2.json` para el estado efectivo; no atribuir éxito real a pruebas offline.

## Bandeja e Historial mínimos reales

Nuevo endpoint **GET /api/v1/analyses/records?page=1&page_size=10**: sesión y rol Verificador, doble propiedad `requested_by` y `created_by`, orden descendente determinista por fecha/UUID, máximo 50 por página y límites de entrada. Una única sentencia PostgreSQL usa la misma instantánea para contar y consultar. El DTO excluye texto original, blobs, credenciales y raw del proveedor. Devuelve 401 sin sesión, 403 a Supervisor/Administrador y no incluye registros ajenos. Las respuestas son `no-store`.

`AnalysisCollection.tsx` muestra código, fecha de Perú, tipo, estado del caso, transporte, normalización, prioridad, puntaje y enlaces autorizados a detalle/Resultado. Reutiliza las proyecciones HU-14/15: cero válido se muestra; pendiente/inválido no reciben valores por defecto. Estados de carga, error/reintento y vacío son diferentes. La búsqueda exacta existente sigue disponible.

Historial muestra una **cronología de registros propios**, expresamente distinta de revisiones humanas. HU-25 requiere eventos de feedback, corrección y asignación aún no implementados; no se inventan eventos ni se declara esa historia completa. No se añadieron contadores HU-19, filtros/orden interactivo HU-20, asignaciones ni edición/eliminación. Supervisor conserva su alcance actual, sin acceso nuevo a casos.

La tabla tiene región de scroll con nombre/descripción, encabezados de columnas/filas y enlaces diferenciados. El teclado alcanza columnas y acciones; al paginar, el foco pasa al encabezado de registros. Menú móvil y navegación mantienen el layout existente. Se comprobaron cinco anchos: 360, 390, 768, 1280 y 1440. Las pruebas específicas utilizan 13 registros nuevos por escenario en esquemas aislados; la principal conserva sus registros reales y la demo sus casos anteriores.

## Matriz HU-06

| Criterio original | Evidencia de cierre |
|---|---|
| CA01: ocho vistas previstas adaptadas | Batería responsive vigente cubre Inicio/Bandeja/Nuevo/Procesamiento/Resultado/Historial/Supervisión/Administración; suites por historia comprueban funciones implementadas en cinco anchos. |
| CA02: formularios y acciones esenciales accesibles sin superposición | Registro/login/roles/jerarquías y enlaces reales de consulta; navegación de tabla a detalle/Resultado; menú y foco por teclado. |
| CA03: tablas extensas con adaptación/desplazamiento | Tablas multicolumna con varias filas desde PostgreSQL; scroll horizontal y todas las acciones disponibles en los cinco anchos. |
| CA04: navegación coherente y legible | Mismo layout/sidebar, menú móvil, rutas y permisos; etiquetas actualizadas de Bandeja/Historial. |
| E1: escritorio, módulos permitidos, menús/formularios/acciones funcionan | Suites responsive y de funciones a 1280/1440; datos y API reales. |
| E2: misma pantalla móvil, acción principal sin controles ocultos | 360/390/768, teclado/menú y navegación autorizada de registros. |
| E3: Bandeja/Historial estrechos, registros y acciones, todas columnas accesibles | `collections.spec.ts`: tablas reales, scroll, paginación, recarga, cero válido, pendientes y acciones; capturas de columnas y acciones. |

## HU-09 y almacenamiento cloud

El usuario confirmó que **no existe una cuenta Storage**. El descubrimiento no halló CLI, conexión cloud ni sesión de suscripción utilizable. No se creó recurso facturable ni cambiaron permisos. El adaptador SDK existente se reutiliza; la principal mantiene Azurite y todas sus referencias.

Se preparó `docs/azure/hu09-storage-template.json`: StorageV2 Standard_LRS/Hot, HTTPS/TLS 1.2, acceso anónimo deshabilitado, contenedor privado y red por IPv4 autorizada. No contiene secretos ni outputs de claves; no está desplegada ni validada por ARM. `scripts/verify-hu09-cloud.py` necesita ejecución explícita y configuración privada del proceso; verifica previamente contenedor existente privado y endpoint Azure HTTPS, conserva esquema aislado/manifiesto y sube PDF/PNG ficticios mediante la API existente, con lectura/hash SDK/descarga, metadatos PostgreSQL y rechazos de acceso. No invoca IA ni modifica la principal. Las pruebas automáticas comprueban que su ejecución normal no conecta ni sobrescribe evidencia auténtica anterior.

La ejecución auténtica queda condicionada a autorización del titular y acceso a un recurso. [Configuración y procedimiento mínimo](AZURE_BLOB_HU09_PREPARADO.md). Costos dependen de región, volumen, operaciones y tráfico; no se afirma costo cero. [Tarifas oficiales Blob](https://azure.microsoft.com/en-us/pricing/details/storage/blobs/).

| HU-09 | Estado y evidencia |
|---|---|
| CA01 formatos/tamaño | Cumplido en API/UI con Azurite; PDF/DOCX/JPG/PNG, MIME/estructura y límites. |
| CA02 Azure Blob y referencia PostgreSQL | **Pendiente cloud**. Azurite/SDK y referencias reales locales no sustituyen Azure. |
| CA03 extracción/preparación cuando es posible | Cumplido: documentos/OCR offline, conservando originales. |
| CA04 falta de texto/error sin inventar contenido | Cumplido: estados sin interpretación ficticia. |
| CA05 incompatible/grande rechazado claramente | Cumplido: suites API/UI/Chromium y mensajes. |
| E1 documento y E2 imagen almacenados/referenciados | Verificados localmente; falta repetición auténtica cloud de CA02. |
| E3 incompatible y E4 sin texto legible | Verificados con servicios locales reales y rechazos/extracción controlada donde corresponde. |

## HU-12 y preservación

HU-12 permanece COMPLETADA: dos llamadas auténticas HTTP 200 anteriores, modelo/prompt, raw e identidad conservados, credenciales solo backend y fallos externos probados con proveedor controlado. La consulta autenticada de metadatos postreinicio fue 200 y no es una inferencia nueva. El caso 16 conserva INVALID, su hash original y campos de prioridad/score nulos. No se presenta como una recomendación validada.

Las firmas privadas de este incremento incluyen los **16 casos previos**, además de usuarios, roles, relaciones, resultados y archivo privado. Se verifican las ocho descargas originales y SHA-256, las cuatro cuentas y los 18 casos demo. `.env` y el ledger anterior se comparan byte por byte, Contexto sigue intacto. Se excluyen únicamente sesiones mutables de las firmas de filas. No se eliminaron volúmenes, objetos ni esquemas persistentes.

## Pruebas, seguridad y archivos

El informe consolidado `integral-final-verification.json` comprueba los XML vigentes sin fallos ni omisiones y separa reportes históricos de ejecución fallida. La regresión usa PostgreSQL/Azurite reales; proveedor HTTP controlado y dobles UI identificados, nunca Azure. Se mantienen las 844 comprobaciones previas y se amplía cobertura de colección, prompt, presupuesto y puertas cloud.

Los fallos intermedios se investigaron: cuatro expectativas de prompt v1 se actualizaron para nuevas solicitudes v2 manteniendo pruebas históricas v1; los selectores de aviso controlado/PENDING se limitaron a su tarjeta de resultado/identidad al coexistir la nueva tabla. No se retiraron pruebas ni validaciones para hacerlas pasar. El primer XML fallido del backend se conserva separado como histórico, sin sumarlo al total final.

Siguen vigentes Argon2id, cookies HttpOnly, Origin/CORS, revocación, Pydantic/SSRF, descarga privada, límites y código inmutable. El consolidador escanea secretos conocidos en archivos candidatos, bundle y objetos Git completos. Las claves y contraseñas no aparecen en capturas ni se publican. Esta comprobación no equivale a auditoría externa ni validación científica del modelo.

Archivos principales: `collection_router.py`, `AnalysisCollection.tsx`, integración en main/auth/layout y CSS; `prompt.py`/`prompt_v1.py`; real_budget/config y aislamiento; `test_collections.py`, `test_prompt_v2.py`, `test_cloud_guards.py`, pruebas UI y Chromium; verificadores integral/cloud, revision de solo lectura `verify-integral-ui.py`/`.cjs` y extensión explícita del verificador Foundry existente; documentación y evidencias. No hubo migraciones ni nuevas librerías.

## Iniciar, verificar y demostrar

Desde PowerShell en `C:\Users\PC\Desktop\TESIS APLICACION`:

```powershell
docker compose up -d --wait
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini current
# Si el backend no está activo:
.\.venv\Scripts\python.exe -m uvicorn app.main:create_app --factory --app-dir backend --host 127.0.0.1 --port 18080 --no-access-log
# Otra terminal, si el frontend no está activo:
.\scripts\frontend.ps1 dev
# Demo en otra terminal, si 5176/18084 están libres:
.\.venv\Scripts\python.exe scripts/run-normalization-demo.py
```

No iniciar duplicados ni regenerar cuentas. Detener servidores con Ctrl+C y contenedores con `docker compose stop`, conservando datos. No configurar arranque global de Windows. Verificación de esta instalación sin inferencias:

```powershell
.\.venv\Scripts\python.exe scripts/verify-integral-preservation.py
.\.venv\Scripts\python.exe scripts/verify-foundry-historical.py
.\.venv\Scripts\python.exe scripts/verify-foundry-demo.py
.\.venv\Scripts\python.exe scripts/verify-integral-delivery.py
```

Las firmas privadas son anteriores al cambio; no reconstruirlas para justificar conservación. Regresión completa: pytest del README; `frontend.ps1 test/build`; `e2e.ps1`; `run-auth-e2e.py` sin opción y con admin/supervision/responsive/text/url/file/context/identity/inference/normalization/priority/score/collections. Los runners E2E comparten puertos y deben ejecutarse secuencialmente. `--collections` no consume IA real.

Guion para el profesor:

1. Readiness y Alembic; login por roles con claves del archivo privado sin proyectarlo. Explicar permisos backend.
2. Principal 5173: Bandeja e Historial, columnas reales, páginas y recarga; mostrar en móvil scroll/teclado y abrir detalle/Resultado de un caso propio. Explicar estados técnicos y ausencia de revisión editorial.
3. Nuevo análisis: texto/contexto, enlace y archivo ficticio; código/fecha, extracción y descarga. Aclarar Azurite hasta disponer de evidencia cloud.
4. Caso auténtico AN-000000000016: respuesta recibida de Foundry, prompt v1, INVALID, original conservado sin prioridad/score. Mostrar metadatos/request ID y recarga. No repetir inferencia.
5. Si la campaña v2 fue autorizada y ejecutada, mostrar exclusivamente su caso nuevo y el estado real registrado en `integral-foundry-v2.json`; no afirmar VALID si no lo es.
6. Demo 5176: identificar proveedor controlado, mostrar Alta/83, Media/50, Baja/0, pendiente e inválido; comparar tabla, detalle y Resultado sin reprocesar casos existentes.
7. Administración/jerarquías en su rol y navegación responsive, evitando cambiar las cuatro cuentas conservadas. Logout y denegación posterior; mostrar XML y preservación.
8. Cerrar con estados verificables y la dependencia cloud restante; no afirmar 15/15 mientras CA02 de HU-09 siga pendiente.

Microsoft anuncia retiro de Phi-4-mini-instruct el 17 de enero de 2027; planificar disponibilidad sin cambiar de modelo durante esta misión. [Calendario oficial](https://learn.microsoft.com/en-us/azure/foundry/openai/concepts/model-retirement-schedule). No se acredita calibración del score, calidad periodística ni verificación factual mediante estas pruebas técnicas.


## Estado final de las quince historias

| Historias | Estado | Evidencia / pendiente |
|---|---|---|
| HU-01 a HU-05 | COMPLETADAS | Regresion de base, persistencia, sesiones, usuarios y jerarquias. |
| HU-06 | COMPLETADA | Cuatro CA y tres Gherkin de su matriz, ocho vistas y tablas de datos reales. |
| HU-07 y HU-08 | COMPLETADAS | Registro textual/enlaces, identidad, permisos e idempotencia. |
| HU-09 | PARCIAL | Falta exclusivamente acreditar CA02 en Blob cloud autentico; recurso inexistente confirmado. |
| HU-10 y HU-11 | COMPLETADAS | Contexto, codigos/fechas unicos e inmutables y consulta privada. |
| HU-12 | COMPLETADA | Integracion autentica anterior conservada; key postreinicio 200/401. |
| HU-13 a HU-15 | COMPLETADAS | Normalizacion estricta y presentacion de prioridad/score desde PostgreSQL; sin datos ficticios atribuidos a Azure. |

Pendiente externo adicional: autorizacion del titular para probar el nuevo prompt en UNA llamada real; por tanto no se afirma que Phi v2 ya produzca JSON valido. Pendiente Storage: autorizacion de creacion y acceso a suscripcion/region/grupo para el recurso concreto preparado. El documento de encargo, seccion 5.5, exige expresamente no consumir hasta recibir una nueva aprobacion. No hubo respuesta aprobatoria a la solicitud adicional durante este incremento.


La bateria backend conserva dos avisos de deprecacion del entorno de pruebas: Starlette/httpx TestClient y pypdf add_js usado para generar un PDF malicioso de prueba. No hubo errores de compilacion ni fallos pendientes; no se actualizaron dependencias durante esta correccion.
