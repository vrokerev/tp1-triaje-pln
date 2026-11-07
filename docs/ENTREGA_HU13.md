# Actualizacion vigente: cierre integral HU-01 a HU-15

**HU-13 permanece COMPLETADA.** Se mantienen parser/contrato estrictos y pruebas historicas v1. Nuevas solicitudes usan tp1-triage-v2; normalizacion controlada verificada, sin atribuir resultados offline al deployment autentico.

[Cierre integral, matrices y evidencia vigente](CIERRE_INTEGRAL_HU01_HU15.md). Bateria: 892 aprobadas (542 backend, 164 frontend, 186 Chromium). Los informes siguientes conservan el alcance y resultados de su fecha.

## Documentacion historica conservada

# Entrega HU-13 · Normalización de respuesta del PLN

**HU-13 COMPLETADA.** Los cinco criterios originales y tres escenarios están verificados con normalización real, FastAPI y PostgreSQL reales. El componente sustituido en las integrales es el proveedor HTTP externo, claramente identificado. Esto **no verifica Foundry auténtico**: HU-12 conserva estado PARCIAL, al igual que HU-06 y HU-09. No se implementan HU-14, HU-15 ni HU-16.

Línea base: commit `619d971`, árbol inicialmente limpio. Antes de modificar código pasaron las 586 pruebas anteriores: 366 backend, 104 frontend y 116 Chromium, además de compilación y verificación de cuentas, 15 casos y ocho archivos. Se reutilizaron Docker/PostgreSQL/Azurite/Vite y la infraestructura controlada. La demo mantiene URL, esquema, sus tres casos anteriores y cuatro usuarios.

## Fuente, criterios y escenarios originales

Se leyó íntegramente HU-13 en `Contexto/HU_TP1_30_Historias_Usuario.docx`, sin modificarlo. Nombre exacto: **Normalización de respuesta del PLN**. Rol: integrante del equipo de desarrollo; Sprint 2, prioridad Alta, 5 SP; vista Procesamiento.

> Como integrante del equipo de desarrollo, quiero validar la estructura y los valores de la respuesta automática, para mostrar únicamente resultados completos y coherentes.

Se revisaron Memoria/Capstone, el contrato de integración, los modelos Analysis/RiskIndicator, diagramas de arquitectura y datos, los módulos de HU-12 y las dependencias de presentación HU-14..16. La [matriz previa](PLAN_HU13.md) registra las decisiones antes de programar.

| Criterio original | Implementación | Prueba / evidencia | Estado |
|---|---|---|---|
| CA01 El adaptador admite solo los niveles LOW, MEDIUM y HIGH y los normaliza para mostrarlos en español. | Literal estricto; mapa backend LOW→Baja, MEDIUM→Media, HIGH→Alta | Tres niveles por HTTP controlado, rechazo de desconocidos/case/espacios; DTO y Chromium | Cumplido |
| CA02 El score se valida como un número entero dentro del rango de 0 a 100. | Pydantic estricto, sin coerción ni clamp | 0/100, negativos, >100, bool, decimal, string y no finitos | Cumplido |
| CA03 La respuesta conserva indicadores, evidencia textual, explicación, modelo y versión del prompt según el contrato definido. | Campos existentes de Analysis e indicadores relacionados/ordenados; fuente original separada | COMMIT/nueva conexión, SHA-256, raw/meta intactos, consulta y recarga | Cumplido |
| CA04 Si falta un campo obligatorio o contiene un valor inválido, el backend no guarda el resultado como validado. | Parseo/contrato completo antes de escritura atómica | Ausentes/extra/tipos, duplicados, límites, rollback SQL real y ausencia de resultado válido | Cumplido |
| CA05 Las fallas de validación se registran con un estado de error recuperable. | INVALID/ERROR y códigos seguros separados del transporte; caso y raw conservados | Score/prioridad inválidos, error SQL y revalidación local sin nueva inferencia | Cumplido |

| Escenario | DADO | CUANDO | ENTONCES | Verificación |
|---|---|---|---|---|
| 1. Respuesta válida | el proveedor devuelve campos y valores conformes al contrato | se ejecuta la validación del adaptador | la respuesta queda normalizada y lista para persistir | Validación y persistencia real; tres niveles y lista vacía |
| 2. Score fuera de rango | el proveedor devuelve un score mayor que 100 o menor que 0 | el backend valida el resultado | rechaza la respuesta y no la presenta como válida | INVALID, campos estructurados vacíos y GET resultado 409 |
| 3. Nivel desconocido | el servicio devuelve una prioridad no contemplada | el adaptador procesa la respuesta | registra el error y conserva el análisis para recuperación | Error de prioridad, raw/identidad/caso conservados y recarga |

No hay criterios originales pendientes de HU-13 ni un criterio que exija una invocación genuina para validar su normalizador. La verificación de esa invocación sigue pendiente en HU-12.

## Contrato y validación estricta

El contrato de `tp1-triage-v1` pide **un objeto JSON puro** con exactamente estos cuatro campos. Modelo/prompt son metadatos backend existentes, no campos elegidos por la respuesta ni por React.

| Campo | Tipo y regla |
|---|---|
| priority_level | LOW, MEDIUM o HIGH, exactamente |
| priority_score | int estricto de 0 a 100, incluidos ambos extremos |
| indicators | Array obligatorio de 0 a 20 elementos |
| indicators[].indicator_type | String no vacío ni solo espacios, 1..100 caracteres |
| indicators[].severity | LOW, MEDIUM o HIGH |
| indicators[].evidence_text | String no vacío, 1..4000 caracteres, fragmento literal del texto registrado |
| explanation | String obligatorio no vacío, 1..2000 caracteres |

Los límites no fijados por el backlog se eligieron conservadores, coherentes con el modelo físico y la explicación breve. La lista vacía se permite porque HU-16 contempla ausencia de indicadores; no se crean indicadores ficticios. Se conserva el orden recibido mediante una posición técnica nullable en RiskIndicator. Las cadenas válidas conservan su significado y contenido: no se corrigen ni recortan.

`normalization.py` define `Output` e `Indicator`, con `ConfigDict(extra="forbid", strict=True, hide_input_in_errors=True)`, Literal y Field estricto para enteros/rangos/longitudes. Rechaza strings numéricos, bool, floats incluso 1.0, NaN/Infinity, enums desconocidos, estructuras incorrectas y campos extras. No rellena campos ausentes con valores por defecto.

Antes del parseo se controla tamaño **32 KiB UTF-8** y profundidad máxima **8**, contando estructura fuera de strings y respetando escapes. `json.loads` exige JSON completo; object_pairs_hook detecta claves duplicadas incluso con escapes Unicode, y parse_constant rechaza no finitos. No se admiten fences Markdown ni extracción de JSON mediante regex, texto libre, trailing data, arrays raíz, reparación o segunda llamada al modelo. Solo se persiste después de validar todo.

Se comprueba que evidence_text figure literalmente en raw_text de Texto/Enlace o extracted_text de Archivo/imagen. Esa coincidencia no verifica hechos ni la calidad del razonamiento. HTML/instrucciones dentro de strings se tratan como datos; se conservan y React los muestra como texto literal, sin eval, HTML activo ni ejecución de Markdown. Se rechazan NUL, controles incompatibles y Unicode inválido. Los errores públicos son códigos/mensajes estáticos sin el cuerpo, valores inválidos ni trazas.

Ejemplo **ficticio de proveedor controlado**, para contenido que incluya «Evidencia literal para revisar»:

```json
{
  "priority_level": "HIGH",
  "priority_score": 83,
  "indicators": [{
    "indicator_type": "CONTROLLED_TEST",
    "severity": "MEDIUM",
    "evidence_text": "Evidencia literal para revisar"
  }],
  "explanation": "Ejemplo ficticio controlado para revisión humana."
}
```

Variantes inválidas: score `101`, `-1`, `"83"`, `83.0` o `true`; prioridad `URGENT`/`Alta`; explicación ausente; evidencia inexistente; propiedad adicional `model_name`. Se rechazan, sin convertirlos a valores válidos. Una variante con `indicators: []` es válida si los demás campos cumplen.

## Arquitectura, API y persistencia

Flujo nuevo: HU-12 confirma y conserva respuesta técnica → módulo de normalización independiente → validación completa → transacción PostgreSQL → consulta estructurada. No se acopla el parseo al transporte HTTP ni se repite la inferencia para reparar errores. El prompt v1 se conserva; la versión del normalizador es independiente: **tp1-triage-normalization-v1**.

| Archivo | Responsabilidad |
|---|---|
| backend/app/inference/normalization.py | Parser acotado, esquema Pydantic, traducción y errores de contrato |
| backend/app/inference/normalization_service.py | Propiedad, validación/persistencia, idempotencia, rollback y consulta estructurada |
| backend/app/inference/service.py | Normalización automática tras una respuesta nueva completa; estado técnico separado |
| backend/app/inference/router.py, schemas.py | Endpoints protegidos y DTO de estado/resultado |
| backend/app/models.py | Metadatos de validación y orden de indicadores, reutilizando campos relacionales |
| backend/migrations/versions/0007_normalized_result.py | Columnas de validación, CHECK y guardas de salida válida inmutable |
| backend/migrations/versions/0008_indicator_order.py | Posición nullable y restricciones para conservar el orden original de indicadores |
| frontend/src/InferencePanel.tsx | Estados VALID/INVALID/ERROR, acción de validar raw histórico y navegación técnica |
| frontend/src/NormalizedResult.tsx, auth.tsx | Vista técnica privada `/resultado?analisis=...`; JSON legible e inerte |
| scripts/hu12_fixture.py | Diez variantes controladas, sin cambiar el comportamiento HU-12 por defecto |
| scripts/run-auth-e2e.py y tests/playwright.normalization.config.ts | Modo --normalization y fixtures históricos aislados por ancho |
| backend/tests/test_normalization.py, frontend/tests/Normalization.test.tsx, tests/e2e/normalization.spec.ts | Cobertura de contrato, SQL real, UI y navegador |
| backend/tests/test_inference.py | Adapta la expectativa del texto libre HU-12 al rechazo estructural explícito de HU-13, conservando la cobertura de transporte |
| scripts/run-normalization-demo.py, verify-hu13-demo.py | Reutilización persistente de la demo y demostración idempotente |
| scripts/verify-hu13-preservation.py, verify-hu13-migration.py, verify-hu13-delivery.py | Conservación, lectura de archivos y consolidación |
| backend/app/main.py, tests/test_persistence.py, scripts/verify-foundation.py | Revisión vigente 0008 |

Se mantienen nueve tablas. Analysis reutiliza priority_level, priority_score, explanation, model_name y prompt_version; RiskIndicator mantiene su FK al mismo análisis. No se almacena un segundo JSON normalizado duplicando esas columnas. Se añaden normalization_status, normalization_schema_version, normalization_source_sha256, normalization_error_code y normalization_checked_at, todos nullable para históricos. El hash corresponde a los bytes UTF-8 de la respuesta técnica textual original.

Las migraciones **0007_normalized_result** y **0008_indicator_order** son aditivas y se aplicaron a PostgreSQL real. No cambian filas previas ni hacen validación masiva. 0008 conserva el orden explícito de indicadores, necesario porque el orden de filas/UUID no representa el orden del proveedor. Los triggers impiden cambiar una salida VALID y su respuesta/meta asociados, o insertar/editar/eliminar sus indicadores. Las revisiones bloquean downgrade destructivo y requieren un plan autorizado de conservación para revertir datos persistidos.

Respuesta original: provider_response, provider_metadata, modelo configurado/reportado, prompt, fecha de respuesta y consumo permanecen intactos. Resultado normalizado: campos relacionales, indicadores, estado/versión/hash/fecha de validación. Se valida que modelo y prompt estén presentes en los metadatos backend; nunca se toman del JSON del proveedor. Se preservan UUID, código formal y fecha original de Analysis.

| Endpoint | Comportamiento |
|---|---|
| POST /api/v1/analyses/{id}/run | Conserva transporte HU-12 y normaliza automáticamente una nueva respuesta completa; no cambia el contrato de entrada `{}` |
| GET /api/v1/analyses/{id}/status | Añade estado/error/mensaje de normalización, disponibilidad de resultado y can_normalize; no realiza inferencia ni valida al consultar |
| GET /api/v1/analyses/{id}/technical-result | Sigue devolviendo el raw original, identificado como salida no validada de esa vista |
| POST /api/v1/analyses/{id}/normalize | Valida únicamente el raw almacenado; `{}` sin extras; admite históricos y reintento local tras ERROR SQL |
| GET /api/v1/analyses/{id}/normalized-result | Devuelve solo un resultado VALID confirmado: identidad, niveles/etiqueta española, score, indicadores ordenados, explicación y metadatos; 409 si no existe |

Todos exigen sesión válida, VERIFIER y propiedad de Content y Analysis. POST requiere Origin permitido; UUID mal formado da 422, sin sesión 401, rol incompatible 403, ajeno/inexistente el mismo 404. Las respuestas son no-store. Enviar JSON, prioridad, score, modelo o raw desde React al endpoint de normalización se rechaza: la fuente es exclusivamente PostgreSQL.

## Estados, transacciones y recuperación

| Situación | Transporte HU-12 | Normalización | Negocio |
|---|---|---|---|
| Caso sin respuesta | NOT_STARTED u otro estado previo | NOT_STARTED, columnas NULL | PENDING u original; normalizar devuelve 409 sin modificarlo |
| Respuesta completa histórica | RESPONSE_RECEIVED | NOT_STARTED | REQUESTED; se ofrece validación local explícita |
| Respuesta conforme | RESPONSE_RECEIVED | VALID | PERSISTED después de confirmar la transacción |
| JSON/contrato inválido | RESPONSE_RECEIVED | INVALID con código específico | FAILED; no hay resultado estructurado válido |
| Fallo de escritura | RESPONSE_RECEIVED | ERROR si PostgreSQL permite registrarlo | FAILED; respuesta original conservada |
| Proveedor fallido/incompleto | FAILED | NOT_STARTED | FAILED; no se valida un transporte incompleto |

No se confunde un fallo de red/autenticación con un JSON inválido. Un HTTP 200 de `/run` puede acreditar recepción de transporte y contener `normalization_status: INVALID`: no significa éxito estructural. La UI lo identifica como rechazo y no ofrece un resultado válido. `VALIDATED` no se publica como etapa intermedia: se valida en memoria y se confirma una única transacción completa como PERSISTED. Ningún lector ve un PERSISTED no confirmado.

Se usa SELECT FOR UPDATE sobre Analysis. Se validan todos los campos, se insertan indicadores con posiciones y se actualiza el padre en una sola transacción. Un fallo revierte todos los campos e indicadores; otra transacción corta registra ERROR cuando DB está disponible. Si DB permanece inaccesible, se devuelve 503 sin prometer que el error pudo persistirse.

POST repetidos/concurrentes devuelven la misma normalización válida, timestamp e indicadores, sin sobrescribirlos. INVALID se conserva idempotentemente para la misma versión/hash. ERROR permite revalidar localmente el mismo raw sin contactar al proveedor. Una respuesta estructuralmente inválida no se arregla automáticamente; queda disponible para la recuperación autorizada futura de HU-18. No se implementó reintento de inferencia ni corrección manual de resultados desde React.

La prueba SQL de rollback provoca un fallo real después de insertar hijos y antes de confirmar el padre: comprueba cero indicadores/score parcial, raw intacto, ERROR persistido y posterior revalidación sin una llamada externa. Las guardas SQL de inmutabilidad también se prueban directamente.

## Resultados y evidencias

| Batería final | Aprobadas | Fallos / omitidas |
|---|---:|---:|
| Backend completo | 457 (366 previas + 91 nuevas) | 0 / 0 |
| Frontend completo | 115 (104 previas + 11 nuevas) | 0 / 0 |
| Chromium completo | 136 (116 previas + 20 nuevas) | 0 / 0 |
| Total | **708** | **0 / 0** |

Los reportes se guardan en `docs/evidencias`: backend-tests.xml, frontend-tests.xml y los XML E2E por historia. hu13-backend-tests.xml es un subconjunto de 91, no se suma dos veces. hu13-verificacion.json consolida conteos, hashes y estados de las dependencias. Las evidencias anteriores regeneradas se conservan desde 619d971 en `evidencias/baseline-hu12`.

Cobertura: tres niveles/español, límites del score y tipos estrictos, JSON inválido/no JSON/fences/duplicados/profundidad/tamaño, campos ausentes/extra, indicadores vacíos/incompletos/ordenados, evidencia literal, cadenas, HTML inerte, metadatos, fuente histórica, nuevas respuestas automáticas, COMMIT/nueva conexión, permisos/IDOR/Origin, doble clic/concurrencia, fallo SQL/revalidación, archivo real conservado e inmutabilidad SQL. La nueva unidad HTTP del backend usa el servidor controlado HU-12; las pruebas históricas siembran respuestas ficticias en su esquema aislado para emular una revisión previa, sin afirmar inferencia cloud. Las unitarias React usan dobles HTTP explícitos y no acreditan persistencia.

El fixture HU-12 por defecto devolvía texto libre. Sus seis recorridos de modalidades conservan transporte RESPONSE_RECEIVED y ahora esperan normalización INVALID/negocio FAILED, sin prioridades ni scores. Se mantienen sus comprobaciones de identidad, secretos, permisos, bytes y metadatos; ese texto no se transformó artificialmente en JSON válido. Tras el ajuste de presentación y estado leído de DB se repitieron las 136 pruebas de inferencia/normalización, frontend completo y recorridos Chromium correspondientes, sin sumarlos otra vez al total.

Chromium verifica cuatro recorridos en **360, 390, 768, 1280 y 1440 px**: validación automática/recarga/permisos; score/prioridad inválidos; Media/Baja/lista vacía/HTML; y raw histórico validado por doble clic con **cero POST /run**. Son API y PostgreSQL reales, sin sustituir el backend. Se revisan diez capturas: procesamiento válido, resultado estructurado, rechazo, tipos válidos y respuesta histórica a 390/1280. Ejemplos: [resultado escritorio](evidencias/hu13-resultado-estructurado-1280.png), [rechazo móvil](evidencias/hu13-normalizacion-rechazada-390.png), [respuesta histórica móvil](evidencias/hu13-respuesta-historica-390.png).

Conservación principal: **15 casos y ocho archivos** originales; se compararon hashes de todas las columnas previas, códigos, UUID, fechas, contexto, propietarios, referencias y usuarios. Ninguno de esos casos principales se normalizó ni recibió una inferencia. Los ocho objetos se recuperaron de Azurite y verificaron por SHA-256. Las cuatro credenciales, roles, relaciones y `.env` mantienen su contenido. Los 18 archivos de Contexto mantienen sus hashes.

Conservación demo: las firmas previas acreditan sus **tres casos y cuatro usuarios** con todas las columnas originales intactas. Se actualizaron procesos y migró el esquema identificado, sin ejecutar el cleanup destructivo del antiguo runner. El nuevo runner conserva esquema y objetos al detenerse. Diez casos nuevos ficticios se crean/recuperan idempotentemente mediante la API; `hu13-demo-verification.json` contiene sus códigos/URLs, estados, hashes raw y campos controlados permitidos, sin credenciales ni texto completo.

Alembic upgrade/check, Ruff, compilación Python y TypeScript/Vite pasan. API principal, Vite y demo responden HTTP 200. Se verificaron otra vez las cuatro cuentas mediante PostgreSQL, login HTTP/navegador, permisos y logout, sin cambios de claves. El escaneo de candidatos Git y bundle no detectó secretos privados conocidos. Permanecen dos avisos de deprecación de dependencias de pruebas (Starlette/httpx y pypdf add_js en un fixture); no producen fallos.

## Operación en Windows

Servicios activos: reutilizarlos y no iniciar duplicados. PowerShell desde el proyecto:

```powershell
Set-Location 'C:\Users\PC\Desktop\TESIS APLICACION'
docker compose up -d --wait
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini upgrade head
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini check
```

Si 18080 está libre, backend; en otra terminal, frontend si 5173 está libre:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:create_app --factory --app-dir backend --host 127.0.0.1 --port 18080 --no-access-log
# Otra terminal, mismo directorio:
.\scripts\frontend.ps1 dev
```

Principal http://127.0.0.1:5173/ingresar; readiness http://127.0.0.1:18080/health/ready. PostgreSQL 55432 y Azurite 10000. Ctrl+C detiene procesos de terminal; `docker compose stop` conserva volúmenes. No se requiere ninguna herramienta global nueva ni Azure.

Demo HU-13, solo si 5176/18084 están libres:

```powershell
.\.venv\Scripts\python.exe scripts/run-normalization-demo.py
# Otra terminal con la demo iniciada:
.\.venv\Scripts\python.exe scripts/verify-hu13-demo.py
```

Abrir **http://127.0.0.1:5176/ingresar**. Se usan las mismas claves privadas y cuentas de la demo conservada. No iniciar el antiguo runner HU-12 sobre esos puertos. Ctrl+C termina únicamente los procesos propios y **conserva** esquema y objetos. `.local/hu13-demo-runtime.json` registra la identidad del esquema/contenedor, sin claves, para reutilizarlos tras reiniciar. En instalación nueva, sin manifiesto ni línea base previa, el runner crea otro esquema aislado y cuatro usuarios de prueba independientes con las claves locales existentes; nunca reconstruye una falsa línea base de conservación. Si un manifiesto existente apunta a un esquema ausente, aborta sin recrearlo silenciosamente.

Pruebas completas, runners secuenciales:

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
.\.venv\Scripts\python.exe scripts/run-auth-e2e.py --normalization
.\.venv\Scripts\python.exe scripts/verify-demo-accounts.py
.\.venv\Scripts\python.exe scripts/verify-foundation.py
.\.venv\Scripts\python.exe scripts/verify-hu13-preservation.py
.\.venv\Scripts\python.exe scripts/verify-hu13-migration.py
.\.venv\Scripts\python.exe scripts/verify-hu13-delivery.py
```

Las comparaciones de conservación necesitan las firmas privadas previas de este equipo; no se distribuyen ni se reconstruyen. Las pruebas aisladas de normalización/persistencia sí son reproducibles en otro equipo. No se agrega configuración ficticia de proveedor a la aplicación principal ni se invoca Foundry.

## Guion del profesor

Consultar claves exclusivamente en `docs/local/ACCESOS_DEMO_LOCAL.txt`, fuera de Git; no proyectarlo ni regenerarlas.

1. **A, válido:** ingresar en 5176 como Verificador. Registrar un texto explícitamente ficticio con `HU13_HIGH` (opcional `HU12_SLOW` para observar la solicitud). Mostrar PENDING/código/fecha, solicitar procesamiento y observar transporte recibido + normalización VALID. Abrir «Ver resultado estructurado (técnico)», señalar Alta/83 como valores del fixture controlado y la advertencia de revisión humana. Recargar y abrir el contenido: identidad y datos se conservan. `HU13_MEDIUM`, `HU13_LOW` y `HU13_EMPTY` demuestran las otras variantes.
2. **B, inválido:** registrar otro texto ficticio con `HU13_SCORE_BAD` o `HU13_PRIORITY_BAD`. Solicitar procesamiento: transporte RESPONSE_RECEIVED y normalización INVALID. Señalar el mensaje específico y ausencia de enlace válido. Abrir raw original, recargar y mostrar código/fecha/contenido intactos. No corregir JSON ni editar SQL. `HU13_MISSING`, `HU13_NOT_JSON` y `HU13_TYPES` amplían la demostración.
3. **C, permisos:** cerrar sesión; el resultado protegido requiere login y la API devuelve 401. Administrador/Supervisor no pueden consultar esos endpoints (403); otro Verificador recibe 404 al intentar un caso ajeno. Las pruebas automatizadas acreditan los tres controles reales.
4. **D, técnica:** ejecutar el comando siguiente. Incluye raw histórico guardado, concurrencia, fallo SQL real/rollback y revalidación local sin llamadas al proveedor. Las respuestas históricas de la demo HU-12 eran texto libre y se conservan; si se elige validarlas explícitamente se rechazan de forma honesta. No es necesario alterarlas para demostrar un éxito: las pruebas aisladas preparan sus propias respuestas históricas conformes.

```powershell
.\.venv\Scripts\python.exe -m pytest -c backend/pyproject.toml backend/tests/test_normalization.py -q --tb=short
```

El verificador de demo prepara diez casos nuevos, cuyas URLs están en `evidencias/hu13-demo-verification.json`. Las respuestas son simulaciones identificadas del proveedor, con normalización y persistencia reales. El fixture `HU13_MALICIOUS` permite mostrar HTML como texto sin ejecución.

## Límites y siguientes historias

La validación comprueba estructura, rangos y coincidencia literal de evidencia; no confirma veracidad, pertinencia, sesgo ni calidad del modelo. Las cotas conservadoras pueden rechazar respuestas largas y requieren revisión explícita antes de ampliarse. No hay reparación automática ni inferencia adicional para corregir JSON. Un resultado válido permanece inmutable; futuros feedbacks deben ser separados.

HU-06 sigue **PARCIAL** por Bandeja/Historial y acciones futuras. HU-09 sigue **PARCIAL** por Azure Blob Storage cloud. HU-12 sigue **PARCIAL** por la invocación auténtica/autorizada de Foundry no realizada. No se consumieron servicios facturables. La experiencia formal de prioridad/score/indicadores de HU-14..16 no se implementó: esta entrega ofrece una consulta técnica HU-13, no sus pantallas funcionales completas.

Para HU-14/HU-15, obtener autorización nueva y leer sus CA/Gherkin. Reutilizar exclusivamente resultados VALID/PERSISTED y el mapa español backend, conservar igualdad con PostgreSQL y las advertencias de priorización/revisión humana, y no mostrar valores definitivos para casos inválidos. Mantener las pruebas responsive y de permisos y revisar la futura Bandeja sin anticiparla. Esta entrega se detiene en HU-13.
