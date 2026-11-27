# Actualizacion vigente: cierre integral HU-01 a HU-15

**HU-12 mantiene su cierre autentico.** Tras el reinicio, metadata autenticada 200 y sin clave 401. Prompt v2 y presupuesto adicional de un intento preparados; no hubo nuevas inferencias porque falta autorizacion adicional del titular. El caso 16 sigue INVALID sin modificaciones.

[Cierre integral, matrices y evidencia vigente](CIERRE_INTEGRAL_HU01_HU15.md). Bateria: 892 aprobadas (542 backend, 164 frontend, 186 Chromium). Los informes siguientes conservan el alcance y resultados de su fecha.

## Documentacion historica conservada

# Estado vigente: HU-12 COMPLETADA

Dos llamadas autenticas HTTP 200 verificadas. El caso integral fue INVALID para HU-13; no produjo prioridad ni score validado. Consultar [cierre real, matriz y evidencia](CIERRE_HU12_FOUNDRY_REAL.md). Regresion vigente: 844 pruebas aprobadas.

## Entrega historica anterior a la prueba autentica

El texto siguiente conserva las condiciones y resultados de la entrega original; sus pendientes cloud fueron resueltos en el cierre enlazado arriba.

# Entrega HU-12 · Integración de PLN mediante backend

**HU-12 PARCIAL — Integración cloud pendiente de verificación.** El adaptador de producción, la solicitud explícita desde la aplicación, la persistencia técnica y las pruebas controladas están implementados. No se ejecutó Microsoft Foundry auténtico: faltan endpoint, deployment, clave, límites efectivos y autorización explícita de consumo. No se creó infraestructura cloud ni se realizaron llamadas de pago. No se implementó HU-13. HU-06 y HU-09 conservan estado PARCIAL.

Base inicial `fb257a9`, árbol inicialmente limpio. Antes de modificar código pasaron las 518 pruebas anteriores (321 backend, 91 frontend, 106 Chromium), compilación y verificación de las cuatro cuentas, códigos y casos. Se reutilizaron Docker/PostgreSQL/Azurite/Vite activos y se reinició exclusivamente la API principal para cargar código nuevo. No se alteró Contexto ni el archivo privado de credenciales ni `.env`.

## Historia original, criterios y Gherkin

Fuente prevalente: `Contexto/HU_TP1_30_Historias_Usuario.docx`, HU-12 completa. Nombre: **Integración de PLN mediante backend**. Rol: integrante del equipo de desarrollo. Sprint 2, prioridad Alta, 8 SP, vista Procesamiento.

> Como integrante del equipo de desarrollo, quiero conectar el servicio Microsoft Foundry con Phi-4-mini-instruct desde un adaptador de backend, para obtener análisis sin exponer la integración al navegador.

La [matriz previa](PLAN_HU12.md) se registró antes de programar. Memoria y Capstone mantienen Microsoft Foundry/Phi-4-mini-instruct, la separación de componentes, revisión humana y contrato de triaje. Se revisaron además los diagramas lógico/físico/componentes/datos, los flujos HU-07..11 y las referencias a Procesamiento del prototipo/plugin local.

| Criterio original | Implementación y prueba | Evidencia | Estado / dependencia |
|---|---|---|---|
| CA01 El backend tiene un módulo de integración independiente que invoca Microsoft Foundry. | Adaptador REST v1 independiente; transporte probado con HTTP externo controlado | provider.py, pruebas backend/Chromium | Implementado y probado en contrato; **pendiente invocación genuina** |
| CA02 La petición utiliza contenido textual del análisis y un contrato de respuesta definido. | Texto almacenado, contexto separado, plantilla y contrato definidos; seis modalidades verificadas | prompt.py, test_inference.py y servidor HTTP controlado | Cumplido en flujo controlado; límites/capacidad del deployment real pendientes |
| CA03 Las credenciales del servicio no se incluyen en el código del navegador ni en la respuesta al usuario. | SecretStr backend, DTO públicos, sin cookies al proveedor, redacción defensiva y escaneo Git | Pruebas de tráfico, clave señuelo y bundle/UI | Cumplido en alcance verificado |
| CA04 El análisis conserva la identificación del modelo y la versión del prompt utilizado cuando se obtiene una respuesta. | model_name/prompt_version existentes, hash de plantilla, metadatos y respuesta técnica tras COMMIT | Nueva conexión PostgreSQL y recarga Chromium | Cumplido con proveedor controlado; confirmar con Foundry real |
| CA05 La integración distingue respuestas exitosas de fallas de proveedor o red. | Estados técnicos y errores seguros, timeout, fallos HTTP/transporte/persistencia | Integración controlada y SQL real | Cumplido controladamente; sin evidencia de incidencias cloud auténticas |

No se declara cumplida integralmente CA01 ni cerrada la historia mediante dobles. CA04 conserva evidencia real en PostgreSQL de una respuesta **controlada**, sin atribuirla al modelo cloud.

| Escenario original | DADO | CUANDO | ENTONCES | Verificación |
|---|---|---|---|---|
| 1. Solicitud válida | existe un análisis con texto procesable y el servicio externo está disponible | el backend invoca el adaptador | recibe una respuesta asociada al análisis y registra el modelo utilizado | HTTP controlado y PostgreSQL: aprobado; Foundry real: NO EJECUTADO |
| 2. Credenciales protegidas | abro las herramientas del navegador de la aplicación | reviso las solicitudes realizadas desde el frontend | no encuentro claves o tokens privados del proveedor de PLN | Chromium/API: aprobado; POST del navegador contiene solo {} |
| 3. Falla externa | el proveedor no está disponible | solicito procesar un análisis | el backend registra la falla y mantiene el caso para recuperación | HTTP 503 controlado, recarga y contenido/identidad/archivos conservados |

## Documentación oficial y decisión de API

Consultada el 4 de noviembre de 2026. Selección de modelo preservada: **Phi-4-mini-instruct**. Utilizar una API compatible OpenAI no sustituye este modelo por GPT.

| Fuente oficial | Decisión respaldada |
|---|---|
| [Endpoints Foundry](https://learn.microsoft.com/en-us/azure/foundry/foundry-models/concepts/endpoints) | Recurso y deployment reales; URL base v1 del recurso, nombre de deployment en model y clave Bearer; Microsoft Entra disponible para futuro despliegue |
| [Ciclo de API v1](https://learn.microsoft.com/en-us/azure/foundry/openai/api-version-lifecycle) | Chat Completions compatible para modelos no OpenAI, sin api-version fechada |
| [Integración de aplicaciones](https://learn.microsoft.com/en-us/azure/foundry/how-to/integrate-with-other-apps) | No iniciar integración nueva con la antigua ruta Model Inference /models |
| [API Model Inference anterior](https://learn.microsoft.com/en-us/rest/api/microsoftfoundry/model-inference/get-chat-completions/get-chat-completions?view=rest-microsoftfoundry-model-inference-2024-05-01-preview) | API anterior marcada deprecated; no se adoptó azure-ai-inference para esta implementación nueva |
| [Disponibilidad regional](https://learn.microsoft.com/en-us/azure/foundry/foundry-models/concepts/models-sold-directly-by-azure-region-availability) | Phi-4-mini-instruct versión 1 figura en el catálogo regional; revisar tipo y región de la suscripción concreta, por ejemplo eastus/eastus2 en la tabla Global Standard |
| [Cuotas Foundry](https://learn.microsoft.com/en-us/azure/foundry/foundry-models/quotas-limits) | Cuotas dependen de suscripción, modelo y tipo de deployment; no se presume capacidad disponible |
| [Tarjeta Microsoft del modelo](https://huggingface.co/microsoft/Phi-4-mini-instruct) | Modelo instruct multilingüe y contexto de hasta 128K; no equivale al límite efectivo de cualquier deployment |
| [Publicación Microsoft sobre Phi y precios](https://azure.microsoft.com/en-us/blog/empowering-innovation-the-next-generation-of-the-phi-family/) | Consumo puede facturarse; confirmar tarifa vigente y condiciones del recurso antes de autorizar llamadas |

Se usa REST con **httpx 0.28.1**, ya fijado en requirements.lock, promovido a dependencia de ejecución. No se añade un SDK ni proveedor alternativo. Llamada prevista: `POST {FOUNDRY_ENDPOINT}/chat/completions`, base v1 copiada del recurso, `Authorization: Bearer <clave del recurso>`, JSON con model=deployment, messages, max_tokens y stream=false. TLS se verifica, no se siguen redirecciones y no se heredan proxies del entorno. No hay API version inventada ni nombre de deployment supuesto.

Las tablas oficiales no acreditan que nuestra cuenta tenga acceso, cuota o un deployment activo. La tarjeta de pesos no acredita los límites de salida del servicio desplegado. Ambos aspectos siguen pendientes. Si el endpoint de la suscripción es de otra modalidad incompatible, revisar esa modalidad oficialmente antes de configurarla; el adaptador no acepta URLs arbitrarias.

## Arquitectura y persistencia

Flujo: React → autorización FastAPI → servicio de procesamiento → preparación de mensajes → adaptador Foundry → persistencia técnica → consulta privada. El adaptador no accede a PostgreSQL. No hay microservicios, colas, procesamiento por lotes ni llamadas al abrir un detalle.

| Archivo | Responsabilidad |
|---|---|
| backend/app/inference/router.py, schemas.py | Tres endpoints, autorización y DTO públicos; fechas UTC compatibles con HU-11 |
| backend/app/inference/service.py | Claim corto, límites globales, estados, recepción y errores de persistencia |
| backend/app/inference/prompt.py | Selección de texto, límites y plantilla versionada |
| backend/app/inference/provider.py | HTTP v1, timeout absoluto, controles de transporte y metadatos permitidos |
| backend/app/core/config.py, .env.example | Configuración privada y bloqueo de llamadas no autorizadas |
| backend/app/models.py, migrations/versions/0006_inference_transport.py | Nueve columnas técnicas nullable, índice y CHECK, sin modificar filas históricas |
| backend/app/main.py, tests/test_persistence.py, scripts/verify-foundation.py | Registro de integración y revisión vigente 0006 |
| frontend/src/InferencePanel.tsx, ContentDetail.tsx, ui/ui.css | Solicitud explícita, consulta acotada, errores y salida técnica como texto literal |
| backend/tests/test_inference.py | 45 pruebas nuevas, PostgreSQL real y proveedor controlado |
| frontend/tests/InferencePanel.test.tsx | 13 pruebas unitarias con dobles HTTP del frontend |
| tests/e2e/inference.spec.ts, playwright.inference.config.ts | 10 escenarios Chromium, cinco anchos |
| scripts/hu12_fixture.py, hu12_test_app.py, run-auth-e2e.py | HTTP de prueba externo, factoría aislada y modo --inference |
| scripts/run-inference-demo.py, verify-hu12-demo.py | Demo aislada reproducible sin cloud y verificación segura |
| scripts/verify-hu12-cloud.py | Estado NO EJECUTADO por defecto; ejecución real requiere flag y configuración autorizada |
| scripts/verify-hu12-preservation.py, verify-hu12-migration.py, verify-hu12-delivery.py | Conservación, lectura de archivos y consolidación de evidencia |

Se mantienen las nueve tablas. La migración **0006_inference_transport** añade inference_status, provider_name, deployment_name, prompt_sha256, input_sha256, provider_response, provider_metadata, provider_responded_at y execution_deadline. Todas admiten NULL, sin backfill que cambie valores históricos. El CHECK restringe estados técnicos y un índice apoya el límite de concurrencia. El trigger de identidad de HU-11 continúa activo. El downgrade se bloquea para evitar borrar respuestas/metadatos sin un plan autorizado de conservación.

Se reutilizan started_at, attempt_count y last_error_code. Al recibir una respuesta de modelo se guardan model_name (modelo configurado), prompt_version y el nombre reportado por el proveedor en metadata.response_model, sin confundirlos. Se conserva una proyección mínima de la respuesta: contenido textual no normalizado y metadatos permitidos, no cabeceras arbitrarias ni cuerpos de error. La salida técnica original de ese intento no se sobrescribe al repetir POST. completed_at, prioridad, score, explanation e indicadores editoriales permanecen sin asignar: todavía no existe resultado validado.

No se mantiene una transacción abierta durante HTTP. El backend cierra la transacción de autenticación, toma un advisory lock transaccional de admisión y bloquea brevemente el caso, confirma RUNNING y libera conexión/locks antes de invocar al proveedor. Una segunda transacción guarda el desenlace. La prueba concurrente toma el mismo bloqueo de fila NOWAIT durante la llamada HTTP y verifica que no está retenido.

## Endpoints y estados reales

Todos requieren sesión, rol VERIFIER y propiedad simultánea de Content y Analysis. POST exige Origin autorizado y un cuerpo vacío `{}` con campos adicionales prohibidos. El cliente no puede elegir endpoint, deployment, modelo, texto o credencial. Las respuestas privadas son no-store. Un caso ajeno e inexistente produce el mismo 404; sin sesión 401, otro rol 403 y UUID inválido 422.

| Endpoint | Comportamiento |
|---|---|
| POST /api/v1/analyses/{analysis_id}/run | Primera solicitud explícita de un caso PENDING, texto desde DB. 200 al recibir respuesta técnica o recuperar intento anterior; 429 por admisión/proveedor, 502 por fallo externo, 504 timeout, 503 configuración/persistencia, 422 texto no utilizable/límites |
| GET /api/v1/analyses/{analysis_id}/status | Identidad, estado técnico, disponibilidad de configuración, mensaje seguro y metadatos; nunca inicia inferencia |
| GET /api/v1/analyses/{analysis_id}/technical-result | Salida técnica del mismo propietario, `normalized:false`; 409 si no existe |

| Evento | Estado de negocio / transporte | Significado |
|---|---|---|
| Registro previo | PENDING / NOT_STARTED | No hay solicitud PLN |
| Configuración ausente/no autorizada | PENDING / NOT_STARTED, NOT_CONFIGURED | POST 503 sin intento, fecha de inicio ni consumo |
| Claim confirmado | REQUESTED / RUNNING | Solicitud iniciada al proveedor |
| Respuesta completa de transporte | REQUESTED / RESPONSE_RECEIVED | Recibida, **sin validación HU-13**; no se usa VALIDATED/PERSISTED |
| Error HTTP/red/timeout/respuesta vacía/incompleta | FAILED / FAILED con código seguro | Caso recuperable conservado; no hay prioridad ficticia |
| Error de guardado | FAILED / FAILED con PERSISTENCE_ERROR si DB permite confirmarlo | Respuesta no guardada como exitosa; ninguna segunda llamada |
| Interrupción sin confirmación y plazo vencido | REQUESTED / INTERRUPTED derivado del lease persistido | Resultado externo incierto, sin reenvío automático |

Una ejecución por caso en HU-12. Doble clic, concurrencia o repetir POST devuelven el estado existente y no hacen otra llamada. Los fallos se mantienen para una recuperación posterior autorizada de HU-18; no se implementó su reintento avanzado. Un caso con operación externa incierta nunca se reenvía por expiración del lease. Si PostgreSQL está completamente inaccesible durante el guardado, no se puede prometer registrar el error: se responde 503 y el estado previo permite informar incertidumbre al recuperar DB. No existe garantía de exactly-once entre una base local y un proveedor remoto; se evita el reenvío automático tras incertidumbre.

## Entrada, límites, prompt y seguridad

Texto y Enlace utilizan raw_text persistido; Enlace no vuelve a visitar URL ni cambia SSRF/DNS/TLS. PDF/DOCX/JPG/PNG utilizan extracted_text persistido con extracción READY. Sin texto utilizable se bloquea con 422, manteniendo contenido y original descargable. El proveedor recibe texto/contexto declarados, nunca binarios, URL para descarga, cookies, correo de sesión ni credenciales de usuario.

Política mínima: máximo 12 000 caracteres de contenido; máximo 24 000 bytes UTF-8 de mensajes serializados; presupuesto conservador de admisión `bytes + 4096 de margen + salida máxima` frente al contexto configurado; sin truncamiento ni segmentación silenciosos. No se afirma que esa estimación sea un conteo exacto de tokens del tokenizer. El límite real de entrada/salida debe confirmarse en el deployment; un rechazo del proveedor se registra como tal.

Por defecto: 512 tokens de salida (configurable 128..4096 y siempre dentro del límite declarado del deployment), timeout absoluto asíncrono de 30 s (1..60), máximo dos llamadas activas (1..4) y diez primeras solicitudes diarias por base/esquema (1..100). Los límites de admisión son transaccionales en PostgreSQL y operan entre procesos que comparten la misma base/esquema. La UI limita la espera del POST a 75 s y las consultas automáticas; no usa porcentajes inventados ni un spinner infinito. Una consulta de estado no consume una llamada al modelo.

El tope diario limita solicitudes, no una cantidad monetaria garantizada. El costo potencial depende de tarifa vigente, tokens de entrada/salida y modalidad contratada. Estimar `tokens_entrada × tarifa_entrada + tokens_salida × tarifa_salida`, con sus unidades, antes de autorizar consumo. No se confirmó una tarifa aplicable a esta suscripción ni se generó cargo.

Plantilla **tp1-triage-v1**, hash SHA-256 calculado sobre versión y texto SYSTEM. Tres mensajes separados: instrucciones de sistema, contenido no confiable y contexto no verificado. El contrato solicitado conserva priority_level, priority_score, indicators/evidence_text y explanation según Memoria; modelo/prompt/estado los registra el backend. HU-12 valida solo el sobre técnico y texto recibido: no normaliza niveles, score ni indicadores de HU-13. La salida se muestra únicamente bajo «Salida no validada · Requiere HU-13 y revisión humana», mediante texto literal React, sin ejecutar HTML/código. Las instrucciones reducen riesgos pero no eliminan alucinaciones ni prompt injection.

HTTP 401/403 del proveedor se registra como PROVIDER_AUTH; 429 como PROVIDER_RATE_LIMIT; 5xx como PROVIDER_UNAVAILABLE; red, timeout y rechazo tienen códigos distintos. Se rechaza respuesta vacía/inesperada, cuerpo >256 KiB y respuesta incompleta (finish_reason diferente de stop); una salida parcial disponible permanece restringida y marcada como fallo. Metadatos incluyen ID de petición seguro cuando existe, modelo reportado, finalización, duración medida y consumo únicamente cuando fue devuelto. Las cifras del proveedor de prueba son ficticias y están identificadas como tales. No se guardan cuerpos completos de error, claves ni prompts en logs; se redacta además una clave que un proveedor pudiera reflejar.

## Configuración que falta para cerrar la historia

Los archivos `.env` existentes permanecieron byte por byte intactos. `.env.example` incorpora las variables nuevas con valores vacíos para datos externos. Configurar **solo en backend**, tras autorización:

| Variable | Valor que debe obtener el responsable |
|---|---|
| FOUNDRY_ENDPOINT | URL base v1 auténtica del recurso, con HTTPS y dominio services.ai.azure.com u openai.azure.com; no URL de proyecto ni ruta legacy /models |
| FOUNDRY_API_KEY | Clave privada del recurso, sin copiarla a informes/Git/frontend |
| FOUNDRY_DEPLOYMENT | Alias exacto de un deployment verificado de Phi-4-mini-instruct |
| FOUNDRY_MODEL | Phi-4-mini-instruct; selección fija de tesis |
| FOUNDRY_CONTEXT_TOKENS | Límite efectivo verificado del deployment |
| FOUNDRY_DEPLOYMENT_MAX_OUTPUT_TOKENS | Máximo efectivo de salida verificado |
| FOUNDRY_CONSUMPTION_APPROVED | true solamente después de autorización explícita de consumo facturable |
| FOUNDRY_MAX_OUTPUT_TOKENS, TIMEOUT_SECONDS, MAX_CONCURRENT, DAILY_REQUEST_LIMIT | Conservar valores conservadores de plantilla o ajustar dentro de sus rangos |

Además faltan suscripción habilitada, recurso/deployment disponible, región/tipo autorizados, permisos, cuota asignada y confirmación de precios. No se provisionaron. La adaptación futura a identidad administrada/Key Vault requiere configurar autenticación Entra conforme al recurso; esta entrega utiliza clave privada backend. No se instala Azure CLI ni se modifica Windows para ello.

## Pruebas, evidencias y conservación

| Batería final | Aprobadas | Fallos / omitidas |
|---|---:|---:|
| Backend completo, PostgreSQL/Azurite reales | 366 (321 previas + 45 nuevas) | 0 / 0 |
| Frontend completo | 104 (91 previas + 13 nuevas) | 0 / 0 |
| Chromium completo | 116 (106 previas + 10 nuevas) | 0 / 0 |
| Total de pruebas ejecutadas | **586** | **0 / 0** |
| Integración auténtica Microsoft Foundry | **NO EJECUTADA** | Configuración y autorización pendientes |

La prueba cloud no se cuenta como aprobada ni como una prueba omitida de la batería local: se registra como verificación externa no ejecutada en `evidencias/hu12-cloud-verification.json`. Los dobles externos están identificados en código, UI y reportes. Los tests del backend utilizan PostgreSQL/FastAPI reales y un servidor HTTP loopback para respuestas/errores/timeout; solo la prueba de conexión fallida usa httpx.MockTransport explícito. Las unitarias React usan dobles HTTP y no acreditan persistencia. Chromium utiliza API/DB reales sin interceptarlas; únicamente se sustituye el proveedor externo mediante una factoría que exige ENVIRONMENT=test y un esquema efímero permitido. La factoría no puede usarse contra el esquema principal.

Las pruebas nuevas cubren seis variantes de entrada, contrato separado, secretos, roles/propiedad, ausencia de configuración, límites, fallos HTTP/red/timeout, salida vacía/inesperada/incompleta, COMMIT/nueva conexión, concurrencia de un mismo caso y entre casos, límite diario, fallo SQL real al guardar, identidad y archivos conservados, y claim vencido sin reinvocación. Los 10 recorridos de navegador repiten éxito/fallo en **360, 390, 768, 1280 y 1440 px**, con recarga, menú móvil, privacidad y ausencia de desbordamiento.

Evidencias: backend-tests.xml, frontend-tests.xml, reportes Chromium originales y hu12-e2e-tests.xml; hu12-backend-tests.xml contiene el subconjunto de 45 sin sumarlo dos veces. `hu12-verificacion.json` consolida la batería. Se conservan seis capturas nuevas: [solicitud móvil](evidencias/hu12-solicitud-controlada-390.png), [respuesta escritorio](evidencias/hu12-respuesta-controlada-1280.png), [fallo móvil](evidencias/hu12-fallo-controlado-390.png) y sus pares 390/1280. Las evidencias anteriores regeneradas se conservan desde fb257a9 en `evidencias/baseline-hu11`.

Conservación: los **15 análisis anteriores**, sus códigos formales/UUID/fechas/contexto/propietarios y todas las columnas originales fueron comparados mediante hashes contra firmas previas privadas. Los **ocho archivos originales** se leyeron desde Azurite y se verificó SHA-256. Se preservaron usuarios, contraseñas, roles y relaciones; las cuatro cuentas pasaron login HTTP/navegador, permisos y logout. Los 18 documentos Contexto mantienen sus hashes. No se procesó ningún caso principal histórico. Las pruebas crean y limpian exclusivamente esquemas/objetos propios. `.local` conserva las firmas privadas y no entra a Git; en otro equipo se reproducen las pruebas aisladas, sin afirmar una comparación contra una línea base que no existe allí.

Alembic upgrade/check, Ruff, compilación Python y TypeScript/Vite pasan. La API principal y Vite responden HTTP 200, PostgreSQL está migrado y Azurite operativo. Permanecen avisos de deprecación de dependencias de pruebas Starlette/httpx y pypdf add_js en un fixture, sin fallos. El escaneo revisa candidatos Git contra secretos privados conocidos; no equivale a una auditoría exhaustiva de seguridad.

## Iniciar, detener y reproducir en Windows

Usar servicios activos; no duplicarlos. PowerShell:

```powershell
Set-Location 'C:\Users\PC\Desktop\TESIS APLICACION'
docker compose up -d --wait
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini upgrade head
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini check
```

Backend si 18080 está libre y frontend en otra terminal si 5173 está libre:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:create_app --factory --app-dir backend --host 127.0.0.1 --port 18080 --no-access-log
# Otra terminal en el mismo directorio:
.\scripts\frontend.ps1 dev
```

Aplicación principal: http://127.0.0.1:5173/ingresar. Readiness: http://127.0.0.1:18080/health/ready. PostgreSQL 55432, Azurite 10000. La principal muestra integración sin configurar y no llama a cloud. Detener procesos de terminal con Ctrl+C y almacenamiento con `docker compose stop`, conservando volúmenes.

Demo controlada aislada, si sus puertos están libres:

```powershell
.\.venv\Scripts\python.exe scripts/run-inference-demo.py
# Otra terminal, con la demo iniciada:
.\.venv\Scripts\python.exe scripts/verify-hu12-demo.py
```

Abrir **http://127.0.0.1:5176/ingresar**, API 18084. Lee en memoria las cuatro claves actuales y crea usuarios de prueba independientes en un esquema propio; no modifica las cuentas principales ni genera otro archivo de claves. Ctrl+C termina sus procesos y limpia solo su esquema/contenedor efímeros. La demo HU-08 anterior en 5175/18082 no se detuvo ni se eliminó. No iniciar una segunda demo HU-12 mientras la actual esté activa.

Regresión completa, runners secuenciales:

```powershell
.\.venv\Scripts\python.exe -m pytest -c backend/pyproject.toml backend/tests -q --tb=short --junitxml=docs/evidencias/backend-tests.xml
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
.\.venv\Scripts\python.exe scripts/run-auth-e2e.py --inference
.\.venv\Scripts\python.exe scripts/verify-demo-accounts.py
.\.venv\Scripts\python.exe scripts/verify-foundation.py
.\.venv\Scripts\python.exe scripts/verify-hu12-preservation.py
.\.venv\Scripts\python.exe scripts/verify-hu12-migration.py
.\.venv\Scripts\python.exe scripts/verify-hu12-cloud.py
.\.venv\Scripts\python.exe scripts/verify-hu12-delivery.py
```

La verificación cloud por defecto no hace llamadas. Solo tras disponer de configuración y aprobación explícita, reiniciar la API y ejecutar manualmente `scripts/verify-hu12-cloud.py --execute-authorized-inference`: crea **un caso ficticio nuevo**, solicita una llamada y registra metadatos seguros tras consultar nuevamente PostgreSQL por la API. No ejecutarlo para probar credenciales ni inferir casos históricos sin autorización. La evidencia actual indica NOT_EXECUTED.

## Demostración ante el profesor y siguiente historia

Consultar credenciales solo en `docs/local/ACCESOS_DEMO_LOCAL.txt`, sin proyectarlo ni reiniciar contraseñas.

1. **Flujo controlado:** abrir 5176, ingresar como Verificador y señalar el aviso de proveedor de prueba. Nuevo análisis → Texto; registrar texto ficticio que incluya `HU12_SLOW`. Mostrar código, fecha y PENDING. Continuar al procesamiento y pulsar Solicitar procesamiento. Mostrar RUNNING mientras ocurre HTTP y luego RESPONSE_RECEIVED. Abrir la salida técnica no validada y recargar: código/fecha/respuesta permanecen.
2. **Error:** registrar otro texto ficticio con `HU12_FAIL`. Solicitar: el servidor HTTP controlado responde 503 y la aplicación registra FAILED con mensaje seguro. Recargar y volver al contenido: permanece intacto. La UI no habilita una segunda inferencia del mismo caso en esta HU.
3. **Casos preparados:** `evidencias/hu12-demo-verification.json` contiene URLs de una respuesta, un fallo y un caso pendiente de la demo activa. El caso pendiente permite mostrar el botón sin editar SQL. La demo es efímera; al detenerla sus URLs dejan de existir. Repetir el verificador recupera los mismos casos mediante idempotencia mientras el caso pendiente no haya sido procesado en la exposición.
4. **Prueba técnica:** ejecutar `pytest -c backend/pyproject.toml backend/tests/test_inference.py -q -k concurrent` con el Python local. Comprueba exclusión real y ausencia de bloqueo de fila durante la llamada externa controlada.
5. **Integración auténtica:** explicar la limitación actual y mostrar la aplicación principal en 5173 con configuración ausente. No presentar la demo como Phi real. Cuando exista autorización, configurar el deployment genuino, ejecutar la prueba separada con texto ficticio y mostrar modelo reportado/configurado, estado persistido, duración y consumo devuelto. No proyectar credenciales ni endpoint privado.

HU-06 sigue PARCIAL por Bandeja/Historial y acciones futuras; la pantalla de Procesamiento incorpora ahora acciones y estados técnicos reales, sin completar su flujo avanzado. HU-09 sigue PARCIAL exclusivamente por Azure Blob Storage cloud; Foundry es otra dependencia y no cierra ese criterio.

Para HU-13: obtener autorización nueva, leer íntegramente sus CA/Gherkin y definir validación estricta del contrato de salida, rangos, indicadores/evidencia y errores recuperables. Reutilizar la respuesta técnica restringida, modelo/prompt e identidad inmutable. Nunca promover RESPONSE_RECEIVED a VALIDATED/PERSISTED hasta validar toda la estructura. HU-17/18 deberán ampliar seguimiento y recuperación sin perder la trazabilidad ni generar consumo duplicado. Esta entrega se detiene en HU-12.
