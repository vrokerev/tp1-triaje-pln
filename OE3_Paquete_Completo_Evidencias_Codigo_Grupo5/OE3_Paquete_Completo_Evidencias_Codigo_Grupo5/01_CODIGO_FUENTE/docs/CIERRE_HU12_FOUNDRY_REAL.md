# Cierre HU-12: Microsoft Foundry auténtico

Ejecución: **5 de noviembre de 2026, America/Bogota** (6 de noviembre UTC). Base: commit `c834c6b`. **HU-12 COMPLETADA**, con dos respuestas HTTP 200 auténticas. La respuesta del caso integral fue **INVALID para HU-13**: no se obtuvo prioridad ni score validado. Esto acredita la integración, sin atribuir calidad o cumplimiento JSON al modelo. HU-13 conserva su estado COMPLETADA por rechazar correctamente el contenido inválido. No se implementó HU-16.

## Configuración y autorización

Recurso `foundry-tp1-meneses`; proyecto `tp1-desinformacion`; deployment y modelo solicitado `Phi-4-mini-instruct`. Tipo comunicado por el titular: Estándar global. Base efectiva: `https://foundry-tp1-meneses.services.ai.azure.com/openai/v1`; operación `POST /chat/completions`. El endpoint de proyecto `/api/projects/tp1-desinformacion` no se utiliza para inferencia.

Se reutilizó el adaptador REST/httpx de HU-12, con API key solo en FastAPI, TLS verificado, host Azure restringido, sin redirecciones, cookies de aplicación ni reintentos de red. La API v1 admite autenticación por clave y no requiere inventar un `api-version` fechado. [Documentación oficial v1](https://learn.microsoft.com/en-us/azure/foundry/openai/api-version-lifecycle).

La clave se introdujo mediante `scripts/enter-foundry-key.ps1`, con entrada oculta; reside en `.env` privado excluido de Git. No se modificaron permisos ACL de Windows ni contraseñas demo. Se preservaron todas las variables ajenas a `FOUNDRY_`, incluida la configuración Blob. No se crearon recursos cloud. El titular confirmó autorización facturable y cuota disponible para **dos llamadas breves**; no proporcionó cifras TPM/RPM.

| Variable local | Valor |
|---|---|
| FOUNDRY_CONTEXT_TOKENS | 8192 |
| FOUNDRY_DEPLOYMENT_MAX_OUTPUT_TOKENS | 768 |
| FOUNDRY_MAX_OUTPUT_TOKENS | 768 |
| FOUNDRY_TIMEOUT_SECONDS | 45 |
| FOUNDRY_MAX_CONCURRENT | 1 |
| FOUNDRY_DAILY_REQUEST_LIMIT | 2 |
| FOUNDRY_CONSUMPTION_APPROVED | true |
| FOUNDRY_REAL_CALL_LIMIT | 2 |

8192/768 son **techos conservadores locales**, no capacidades ni cuotas medidas del deployment. El catálogo anuncia 128k de contexto y 4096 de salida para el modelo; no se atribuyen esos máximos a nuestra cuota. [Catálogo oficial](https://ai.azure.com/catalog/models/Phi-4-mini-instruct). La prueba mínima redujo la salida a 128; la integral permitió 768 y terminó por `stop`, no por límite de salida.

## Dos llamadas, sin repetición

La comprobación previa validó TLS 1.3 y consultó metadatos autenticados en `/openai/v1/models` y `/openai/v1/models/Phi-4-mini-instruct` (200). Esos GET no son inferencias ni la antigua base `/models`.

| Evidencia auténtica | Conectividad | Aplicación integral |
|---|---|---|
| Fecha UTC | 2026-11-06 01:52:08 | 2026-11-06 01:52:59–01:53:02 |
| HTTP | 200 | 200 |
| Modelo reportado | phi4-mini-instruct | phi4-mini-instruct |
| Request ID | 1bdf5fdb-d738-4c62-85a8-f1d2ce58f5b3 | 92f6607e-1806-479a-b37c-3330fe3960e7 |
| Duración | 1984 ms | 2969 ms |
| Tokens entrada / salida / total | 11 / 5 / 16 | 98 / 74 / 172 |
| Resultado | marcador CONEXION_OK | respuesta asociada al caso; normalización INVALID |

Metadatos sanitizados: [conectividad](evidencias/foundry-real-connectivity.json), [flujo completo](evidencias/hu12-cloud-verification.json), [diagnóstico](evidencias/foundry-real-normalization-diagnostic.json), [consumo](evidencias/foundry-real-consumption.json). No se guarda el objeto HTTP completo ni encabezados privados.

El presupuesto persistente reserva cada intento **antes del envío**, incluso si hubiese timeout. No se reinicia por cambio de día, reinicio ni errores. Con dos reservas, la API bloquea nuevas solicitudes; no borrar ni restablecer `.local/foundry-real-budget.json`. Un estado corrupto o bloqueo incierto impide enviar. Las recapturas posteriores solo consultaron datos existentes. **No hubo tercera inferencia**.

## Caso real y persistencia

Se registró desde React, autenticado como Verificador, un único texto ficticio nuevo. Código **AN-000000000016**; UUID **aaae58c8-dfa7-452a-b5c4-8d2bba4c106f**; contenido **41b96a13-6732-4417-9330-8c6b9efc9dde**; creación `2026-11-06T01:52:59.516724Z`. El navegador invocó FastAPI, sin solicitudes directas a Azure. FastAPI envió texto/contexto al adaptador real con `tp1-triage-v1`.

El transporte terminó `RESPONSE_RECEIVED`. La respuesta original tiene 347 caracteres y no es JSON parseable desde el carácter inicial: `NORMALIZATION_JSON_INVALID`. No comienza con un fence Markdown. La causa de la salida no estructurada no está demostrada; no se atribuye a truncamiento (finish_reason `stop`). El estado de negocio es `FAILED` por normalización, distinto de un fallo de conexión.

Se conservó el original en PostgreSQL; SHA-256 `a4b7ebace9f6c1a8e1dfee55f01e3835bc3b9796edf2bc4ab10bc20f9d9b3304`. Una conexión nueva recuperó el mismo hash, identidad, fechas, modelo, prompt y estado. Prioridad y score permanecen `null`. No se reparó JSON, rellenaron campos ni alteraron HU-13, prioridad o score. La pantalla Resultado informa el rechazo y conserva la advertencia de revisión humana.

Capturas reales: [Procesamiento 1280](evidencias/hu12-foundry-real-procesamiento-1280.png), [Resultado 1280](evidencias/hu12-foundry-real-resultado-1280.png), [Resultado 390](evidencias/hu12-foundry-real-resultado-390.png). Capturas anteriores con proveedor controlado conservan su etiqueta y no se usan como prueba de Azure.

## Matriz de aceptación HU-12

Fuente: `Contexto/HU_TP1_30_Historias_Usuario.docx`, conservada sin cambios. La transcripción completa de la historia está en la entrega histórica y su plan.

| Criterio / escenario | Evidencia y resultado |
|---|---|
| CA01: módulo independiente que invoca Foundry | Adaptador existente reutilizado; dos HTTP 200 al recurso auténtico. Cumplido. |
| CA02: contenido textual y contrato definido | Caso nuevo registrado en React, plantilla v1 y contrato HU-13 enviados; salida no conforme rechazada. Cumplido para integración; no se afirma JSON válido del proveedor. |
| CA03: credenciales ausentes del navegador/respuesta | Cero solicitudes Azure desde navegador; escaneo de bundle, archivos candidatos e historia Git y respuestas API. Cumplido en alcance verificado. |
| CA04: identificación del modelo y versión del prompt persistidas | Modelo configurado, modelo reportado y tp1-triage-v1 recuperados de PostgreSQL. Cumplido. |
| CA05: distinguir respuesta recibida de fallos externos | Respuesta real recibida diferenciada de INVALID; fallos/red/timeout/HTTP probados con proveedor controlado. Cumplido. No se provocó un 503 real de Azure. |
| E1: texto válido y servicio disponible | Flujo auténtico React → FastAPI → Foundry → HU-13 → PostgreSQL; respuesta asociada al caso. Cumplido. |
| E2: inspección del navegador sin secretos | Tráfico, bundle y respuestas inspeccionados sin clave. Cumplido. |
| E3: servicio no disponible, registrar fallo y conservar caso | Regresión con fallos HTTP/red controlados y persistencia real. Cumplido con doble explícito; no prueba de caída real Azure. |

Pendientes HU-12: ninguno respecto de sus criterios. **Limitación:** no se demostró una recomendación auténtica con JSON válido, prioridad o score; no confundir cierre de integración con cumplimiento del contrato por esta respuesta.

## Pruebas y preservación

**844 aprobadas: 514 backend + 159 frontend + 171 Chromium.** Son las 838 anteriores más seis pruebas de presupuesto/aislamiento. PostgreSQL y Azurite reales se emplean donde corresponde; la inferencia de regresión usa el proveedor HTTP controlado. Las pruebas UI unitarias usan dobles HTTP. `pytest` y el runner Chromium aíslan configuración de Foundry antes de cargar Settings: no consumen Azure. Ruff y compilación TypeScript/Vite aprobaron.

Se corrigió una carrera del test de logout en HU-07/HU-08: ahora espera el 204 y la pantalla de login antes de seguir. El primer intento fallido se conserva en `foundry-regression-logout-race.xml`, fuera del cómputo final; los XML vigentes contienen todas las baterías aprobadas. No se cambió autenticación de producción.

Los 15 análisis previos, sus relaciones/resultados y ocho objetos originales con lectura/hash se conservaron; ahora hay 16 casos principales. Las cuatro cuentas, hashes de contraseña, credenciales privadas, Contexto y configuración no Foundry permanecen intactos. Demo controlada: 18 casos y cuatro cuentas conservados, sin reprocesamiento. Las 227 evidencias raíz de c834c6b se archivaron byte por byte en `evidencias/baseline-hu15`. No hubo nueva migración; revisión `0008_indicator_order` comprobada.

Permisos del caso real: sin sesión 401; propietario 200 (resultado normalizado 409 por INVALID); Administrador y ambos Supervisores 403; respuestas `no-store`; cierre de sesión 204. El acceso de otro Verificador se prueba en esquemas aislados, sin crear una quinta cuenta principal. El escaneo de secretos cubre valores conocidos en archivos versionables, bundle e historia Git; no equivale a auditoría independiente. [Consolidación verificable](evidencias/foundry-real-final-verification.json).

## Consumo y costo

El proveedor reportó **188 tokens**: 109 de entrada y 79 de salida. Referencia pública consultada: USD 0.075/millón entrada y USD 0.30/millón salida; estimación **USD 0.000031875**. No es factura, costo contractual, impuestos ni confirmación de créditos aplicados. [Tarifas Microsoft](https://azure.microsoft.com/en-us/pricing/details/ai-foundry-models/microsoft/), [API pública Retail Prices](https://prices.azure.com/api/retail/prices); selección sanitizada en `foundry-real-pricing-reference.json`. Las cuotas numéricas de la suscripción no fueron reveladas y no se inventan.

## Archivos y ejecución Windows

| Archivos | Responsabilidad |
|---|---|
| backend/app/inference/real_budget.py; core/config.py; inference/provider.py y service.py | Presupuesto persistente y rechazo antes de consumir; reutilizan integración existente. |
| backend/tests/test_real_budget.py; tests/conftest.py; scripts/test_foundry_environment.py; run-auth-e2e.py | Seis pruebas nuevas y aislamiento cloud de regresión. |
| scripts/verify-hu12-cloud.py; foundry-real-ui.cjs | Puerta explícita de autorización, flujo auténtico y recuperación posterior sin repetir inferencia. |
| scripts/enter-foundry-key.ps1; .env.example | Entrada privada y plantilla segura. |
| scripts/verify-foundry-preservation.py; verify-foundry-historical.py; verify-foundry-demo.py; verify-foundry-delivery.py | Verificación de conservación, objetos, demo y consolidación de solo lectura. |
| frontend/src/InferencePanel.tsx; tests/e2e/text-content.spec.ts y url-content.spec.ts | Texto de interfaz actualizado y espera correcta de logout en pruebas. |
| docs y docs/evidencias | Cierre, estado global, evidencia real separada de fixtures y archivo histórico. |

Desde PowerShell, sin instalar herramientas globales ni cambiar Windows:

```powershell
Set-Location 'C:\Users\PC\Desktop\TESIS APLICACION'
docker compose up -d --wait
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini current
# Terminal backend (solo si no está activo):
.\.venv\Scripts\python.exe -m uvicorn app.main:create_app --factory --app-dir backend --host 127.0.0.1 --port 18080 --no-access-log
# Otra terminal frontend (solo si no está activo):
.\scripts\frontend.ps1 dev
# Otra terminal demo (solo si 5176/18084 están libres):
.\.venv\Scripts\python.exe scripts/run-normalization-demo.py
```

Ya están operativos principal y demo. No iniciar duplicados. Para detener: Ctrl+C en servidores y `docker compose stop`, conservando volúmenes. No regenerar cuentas. Las instrucciones completas de instalación/versiones y las baterías por historia permanecen en README y entregas individuales.

Verificación de esta instalación sin nuevas inferencias:

```powershell
.\.venv\Scripts\python.exe scripts/verify-foundry-preservation.py
.\.venv\Scripts\python.exe scripts/verify-foundry-historical.py
.\.venv\Scripts\python.exe scripts/verify-foundry-demo.py
.\.venv\Scripts\python.exe scripts/verify-foundry-delivery.py
```

Estos verificadores dependen de las firmas privadas anteriores de este equipo; no reconstruirlas para simular preservación. No volver a ejecutar opciones de inferencia autorizada ni restablecer el presupuesto.

## Demostración y siguientes pasos

**A. Azure auténtico:** ingresar como Verificador en http://127.0.0.1:5173/ingresar usando el archivo privado sin proyectarlo. Abrir http://127.0.0.1:5173/resultado?analisis=aaae58c8-dfa7-452a-b5c4-8d2bba4c106f ; mostrar código/fecha, Procesamiento, modelo/prompt y rechazo HU-13. Recargar, contrastar JSON de evidencia/request ID y hash PostgreSQL. Explicar que la conexión sí funcionó, pero el modelo no entregó JSON válido. No pulsar una nueva inferencia. Cerrar sesión y demostrar rechazo del acceso.

**B. Proveedor controlado:** ingresar en http://127.0.0.1:5176/ingresar y abrir los cinco casos de `foundry-controlled-demo-verification.json`: Alta/83, Media/50, Baja/0, pendiente e inválido. Identificar verbalmente y en evidencia que son respuestas preparadas del proveedor HTTP de pruebas. PostgreSQL y UI son reales. El código AN-000000000016 también puede existir en ese esquema: comprobar siempre puerto y UUID; no atribuirlo al caso Azure.

Posible mejora, aún **no aplicada**: versionar `tp1-triage-v2` con texto/contexto en un solo mensaje de usuario y contrato JSON explícito (propiedades, enums, score entero, evidencia literal, sin prosa ni fences). Mantener v1 e historia intactas. No se ha demostrado la causa exacta del incumplimiento ni soporte de JSON estricto en este deployment; verificar capacidades oficiales antes de usarlo. Una nueva prueba facturable requiere nueva autorización y presupuesto; no está incluida en esta entrega.

Microsoft anuncia retiro de Phi-4-mini-instruct para **17 de enero de 2027**: planificar continuidad sin cambiar arbitrariamente el modelo de tesis. [Calendario oficial de retiros](https://learn.microsoft.com/en-us/azure/foundry/openai/concepts/model-retirement-schedule). Permanecen pendientes HU-06 (vistas/acciones futuras) y HU-09 (Blob cloud). Estado global: **13 completas y dos parciales**. No se inicia HU-16 ni se afirma validación científica del modelo.
