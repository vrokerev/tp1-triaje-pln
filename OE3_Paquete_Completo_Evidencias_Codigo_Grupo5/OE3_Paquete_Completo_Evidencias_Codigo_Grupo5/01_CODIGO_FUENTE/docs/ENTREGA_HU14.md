# Actualizacion vigente: cierre integral HU-01 a HU-15

**HU-14 permanece COMPLETADA.** Bandeja/Historial ahora muestran la misma prioridad validada recuperada desde PostgreSQL, sin reclasificar ni asignar valores a pendientes/invalidos.

[Cierre integral, matrices y evidencia vigente](CIERRE_INTEGRAL_HU01_HU15.md). Bateria: 892 aprobadas (542 backend, 164 frontend, 186 Chromium). Los informes siguientes conservan el alcance y resultados de su fecha.

## Documentacion historica conservada

# Entrega HU-14 · Presentación de prioridad del caso

Fecha de cierre de verificación: 5 de noviembre de 2026, America/Bogota. Proyecto: `C:\Users\PC\Desktop\TESIS APLICACION`.

**HU-14 COMPLETADA.** Los cuatro criterios originales y tres escenarios Gherkin se verificaron mediante Resultado, detalle y la fila real de consulta privada individual. La regresión completa final aprobó **762 pruebas**, cero fallos y cero pendientes. No se implementó HU-15. HU-06, HU-09 y HU-12 permanecen PARCIALES.

## 1. Resumen y línea base

El Verificador consulta una única prioridad recomendada —Alta, Media o Baja— recuperada desde un resultado HU-13 validado y persistido en PostgreSQL. Resultado, detalle y la fila de consulta individual por código utilizan la misma proyección del backend. Los casos pendientes, inválidos o fallidos muestran que no existe prioridad disponible.

Se verificó el commit local `2436d25` y el árbol inicialmente limpio. Antes de modificar código se aprobaron las 708 pruebas anteriores: 457 backend, 115 frontend y 136 Chromium, además de compilación, cuentas y preservación. El plan previo está en [PLAN_HU14.md](PLAN_HU14.md); la evidencia inicial está en [hu14-baseline-verification.json](evidencias/hu14-baseline-verification.json). Se leyeron HU-14 completa, Memoria, Capstone, arquitectura/modelo, normalizador y entregas HU-12/HU-13, además del prototipo local Figma.

Las 150 evidencias de `2436d25` se archivaron sin alterar sus bytes en [baseline-hu13](evidencias/baseline-hu13). Los informes y capturas de la carpeta principal son las ejecuciones de regresión actuales; los documentos de entregas anteriores conservan sus resultados históricos.

## 2. Fuente y criterios originales

Fuente inalterada: `Contexto/HU_TP1_30_Historias_Usuario.docx`. Nombre exacto: **Presentación de prioridad del caso**. Sprint 2; prioridad Alta; 3 SP; vistas Resultado/Bandeja; rol Verificador.

> Como verificador, quiero visualizar una recomendación de prioridad Alta, Media o Baja, para identificar qué casos requieren una revisión preferente.

| Criterio original | Implementación y evidencia | Estado específico |
|---|---|---|
| CA01 El resultado muestra exactamente uno de los niveles Alta, Media o Baja cuando existe un análisis validado. | Una etiqueta visible desde API/DB; tres niveles, recarga y consulta nueva. Pruebas `test_priority.py`, `Priority.test.tsx` y E2E HU-14. | Cumplido |
| CA02 La bandeja muestra el mismo nivel de prioridad almacenado para cada análisis. | Consulta exacta privada existente, presentada como una fila real. Misma proyección en fila, detalle y Resultado; comparación de código y fecha. | Cumplido en consulta individual disponible |
| CA03 La interfaz identifica el valor como prioridad de revisión, no como veredicto verdadero/falso. | Sección «Prioridad recomendada» y explicación de revisión humana/no verificación de veracidad. Texto y color, contraste medido. | Cumplido |
| CA04 Un análisis sin respuesta válida no muestra una prioridad definitiva. | Campos nulos y ausencia de etiqueta para pendientes, transporte sin normalizar, INVALID, ERROR y fallo externo; sin Baja predeterminada. | Cumplido |

CA02 se interpreta con el alcance autorizado: cada análisis propio consultado por su código devuelve una fila real coherente con su detalle. La pantalla dice «Resultado de consulta individual por código» y advierte que el listado general sigue pendiente. El criterio no exige filtros, contadores ni registros generales; estos pertenecen a HU-19/HU-20. No se afirma haber implementado una Bandeja general.

## 3. Escenarios Gherkin originales

| Escenario | DADO | CUANDO | ENTONCES | Evidencia |
|---|---|---|---|---|
| 1. Prioridad disponible | existe un análisis validado con nivel HIGH | abro su detalle | visualizo la prioridad Alta como recomendación de revisión | API PostgreSQL y E2E tres niveles, detalle y Resultado |
| 2. Coherencia entre vistas | un análisis validado aparece en la bandeja | abro su detalle desde la fila | la prioridad del detalle coincide con la de la bandeja | Fila real por código → enlace existente al detalle → Resultado; recarga |
| 3. Análisis fallido | el análisis tiene un estado de error | intento consultar el resultado | no se presenta una prioridad automática como si fuera válida | Resultado INVALID sin etiqueta; backend ERROR/FAILED; UUID/código/contenido conservados |

## 4. Implementación y responsabilidades

No se añadieron dependencias, tablas ni migraciones. Sigue vigente `0008_indicator_order`; `alembic upgrade head` y `alembic check` pasan. No hay un segundo almacén ni lógica nueva de clasificación.

| Archivo creado/modificado | Responsabilidad |
|---|---|
| `backend/app/inference/priority.py` (nuevo) | Proyección de consulta y contrato Pydantic compartido; elegibilidad VALID/PERSISTED y mensajes seguros. |
| `backend/app/inference/normalization_service.py` | Conserva la normalización HU-13; restringe la consulta válida a la elegibilidad común. No escribe al consultar. |
| `backend/app/inference/schemas.py`, `service.py` | DTO/estado con proyección común e identificador del contenido para navegación de resultados no disponibles. |
| `backend/app/contents/schemas.py`, `service.py` | Ampliación aditiva de detalle, registro y referencia por código. La referencia pública de consulta mantiene sus campos mínimos; no incorpora score/raw/indicadores. |
| `frontend/src/PriorityCard.tsx` (nuevo) | Etiqueta y semántica compartidas; muestra la etiqueta recibida, sin traducir niveles ni calcular score. |
| `frontend/src/NormalizedResult.tsx` | Resultado funcional, identidad, prioridad y navegación. Consulta estado ante 409; inspección técnica HU-13 en `details/summary`. |
| `frontend/src/AnalysisLookup.tsx` | Fila individual, prioridad, enlaces privados y código en URL para repetir la consulta al recargar. |
| `frontend/src/ContentDetail.tsx` | Misma recomendación en el detalle abierto desde la fila; refresca al alternar detalle/procesamiento. |
| `frontend/src/InferencePanel.tsx`, `styles.css` | Enlace al Resultado y estilos legibles, sin animaciones alarmistas, con foco y acciones táctiles. |
| `backend/tests/test_priority.py` (nuevo) | 22 pruebas con PostgreSQL real y proveedor HTTP controlado. |
| `frontend/tests/Priority.test.tsx` (nuevo) | 17 pruebas de UI con dobles HTTP explícitos. |
| `tests/e2e/priority.spec.ts`, `tests/playwright.priority.config.ts` (nuevos) | 15 pruebas Chromium/FastAPI/PostgreSQL, cinco anchos y 30 capturas. |
| `scripts/run-auth-e2e.py` | Modo `--priority`, reutilizando la infraestructura de pruebas aislada. |
| `scripts/verify-hu14-demo.py` (nuevo) | Cinco casos idempotentes por API y lectura desde conexión PostgreSQL nueva; preservación de demo anterior. |
| `scripts/verify-hu14-preservation.py`, `verify-hu14-migration.py` (nuevos) | Firmas anteriores, 15 identidades y lectura/hash de los ocho archivos reales. |
| `scripts/verify-hu14-delivery.py` (nuevo) | Consolida XML, capturas, preservación y escaneo de secretos conocidos. |
| `backend/tests/test_analysis_identity.py` | Verifica la extensión mínima del DTO sin perder restricciones de HU-11. |
| `frontend/tests/Normalization.test.tsx`, `tests/e2e/normalization.spec.ts` | Mantienen la comprobación técnica HU-13 abriendo su desplegable y usando el nombre actualizado del enlace. |
| `scripts/verify-foundation.py`, `README.md`, `docs/ENTREGA_HU06.md` | Alcance y procedimientos actualizados; historias parciales siguen parciales. |

## 5. API y contrato de prioridad

Se reutilizan rutas existentes, sin nuevas operaciones de escritura:

| Endpoint GET | Uso |
|---|---|
| `/api/v1/analyses/{id}/normalized-result` | Resultado completo HU-13 y prioridad; 409 si no es VALID/PERSISTED. |
| `/api/v1/analyses/{id}/status` | Estado real y prioridad elegible; permite consultar pendientes sin inventar resultado. |
| `/api/v1/analyses/by-code/{code}` | Identidad mínima y prioridad para una fila de consulta propia. |
| `/api/v1/contents/{id}` | Contenido/identidad y misma prioridad en detalle. |

El contrato aditivo común contiene:

```typescript
{
  priority_available: boolean;
  priority_level: 'LOW' | 'MEDIUM' | 'HIGH' | null;
  priority_label: 'Baja' | 'Media' | 'Alta' | null;
  priority_message: string;
  priority_provider_mode: string | null;
}
```

Se reutiliza **exclusivamente** `LABELS` de `backend/app/inference/normalization.py`: LOW→Baja, MEDIUM→Media, HIGH→Alta. La proyección lee `Analysis` ya recuperado por la consulta autorizada; no ejecuta un proveedor ni normaliza de nuevo. React no posee un mapa de traducción ni umbrales. Las pruebas LOW/100, MEDIUM/0 y HIGH/1 confirman que el nivel almacenado prevalece sobre cualquier interpretación del score.

`priority_provider_mode` identifica el origen almacenado del resultado, incluso si la configuración del proveedor actual cambia. El estado de integración conserva su `provider_mode` original y su significado de transporte. Las sesiones HttpOnly/Argon2id, autorización exclusiva de Verificador, ambas relaciones de propiedad, 401/403/404 seguros, validación UUID/código y `Cache-Control: no-store` se mantienen. La API no recibe prioridades nuevas desde el navegador.

## 6. Estados y semántica

| Situación persistida | Presentación |
|---|---|
| PENDING sin ejecución | «Prioridad aún no disponible. Análisis pendiente». Sin etiqueta. |
| REQUESTED / RUNNING | No hay resultado estructurado válido y persistido. Sin etiqueta. |
| RESPONSE_RECEIVED sin normalización válida | Respuesta de transporte recibida; todavía no habilita una recomendación. |
| INVALID / ERROR | Prioridad no disponible, caso conservado; permite volver al procesamiento para las acciones ya autorizadas. |
| FAILED / INTERRUPTED | Procesamiento sin resultado válido; no crea un nivel predeterminado. |
| VALID con estado distinto de PERSISTED | No habilita prioridad; prueba de defensa con estados históricos inconsistentes en un esquema de test. |
| VALID y PERSISTED | Exactamente una etiqueta Alta, Media o Baja desde el nivel guardado. |

La explicación visible es: «Prioridad recomendada para revisión humana. No representa una verificación de veracidad». La decisión editorial requiere revisión periodística humana. No se presenta porcentaje de falsedad ni veredicto. El score, explicación e indicadores conservan su JSON técnico HU-13 en un desplegable accesible, con la advertencia original; esto no implementa HU-15/HU-16.

## 7. Accesibilidad y responsive

Chromium verifica **360, 390, 768, 1280 y 1440 px**. Comprueba etiqueta visible única, texto completo, código sin recorte, ausencia de desbordamiento horizontal, links de al menos 44 px de alto, `summary` accesible mediante Tab/Enter y foco de 3 px. El contraste texto/fondo de cada etiqueta se mide en el navegador y debe ser al menos 4.5:1. Los tres niveles tienen texto y color; Baja usa azul discreto, sin connotar veracidad.

La tabla de consulta tiene `caption`, encabezado y una sola fila de datos. Los estados no disponibles conservan identidad y navegación. Se revisaron capturas reales de estados representativos en los cinco anchos, además de las aserciones de visibilidad; la revisión y sus hashes están en `evidencias/hu14-visual-review.json`. Son verificaciones básicas de accesibilidad; no constituyen una auditoría WCAG integral ni validación con usuarios de HU-30.

Capturas: [Alta móvil](evidencias/hu14-alta-390.png), [Media móvil](evidencias/hu14-media-390.png), [Baja móvil](evidencias/hu14-baja-390.png), [Alta escritorio](evidencias/hu14-alta-1280.png), [fila individual](evidencias/hu14-consulta-individual-390.png), [pendiente](evidencias/hu14-pendiente-390.png), [inválido](evidencias/hu14-invalido-390.png). La carpeta contiene las seis situaciones en los cinco anchos: 30 PNG.

## 8. Pruebas y evidencia técnica

| Batería | Resultado disponible |
|---|---|
| Backend completo HU-01..14 | **479 aprobadas**, incluidas las **22** nuevas HU-14; PostgreSQL/Azurite reales. |
| Frontend completo | **132 aprobadas**, incluidas las **17** nuevas HU-14. |
| Chromium específico HU-14 | **15 aprobadas**, cero fallos/errores; 30 capturas. |
| Chromium regresión HU-01..13 | **136 aprobadas nuevamente** después de los cambios; con HU-14 suman **151 Chromium**. |
| TypeScript/Vite, Ruff, compileall | Aprobados. Sin nuevas dependencias ni cambios de versiones. |
| Alembic upgrade/check | Aprobados; revisión `0008_indicator_order`, sin operaciones nuevas. |

Los XML de `docs/evidencias` son evidencia ejecutable. `hu14-verificacion.json` consolida **762 pruebas aprobadas**, cuatro criterios, tres escenarios, 30 capturas y preservación. No sumar otra vez los subconjuntos HU-14 backend o frontend al total de sus baterías completas.

Cobertura adicional solicitada: prioridad única en cada nivel; persistencia en nueva conexión; igualdad API/DB/vistas; recargas y código/fechas; PENDING/REQUESTED/RUNNING/RESPONSE_RECEIVED/INVALID/ERROR/FAILED; nivel desconocido y score inválido; sin defaults ni cálculo por score; mensaje humano; sesión, roles y caso ajeno; UUID/código inválidos; raw/score/indicadores/identidad inalterados; número de llamadas al proveedor invariable al consultar; responsive, teclado, contraste y regresión.

Los tests backend crean esquemas efímeros PostgreSQL y hacen COMMIT/lectura reales; no usan SQLite ni mocks de DB. El proveedor externo se sustituye por el servidor HTTP de loopback de HU-12/HU-13, identificado como `CONTROLLED_PROVIDER_TEST`. Algunas pruebas de estados históricos insertan fixtures SQL explícitos exclusivamente en el esquema efímero. Las unidades React usan dobles HTTP para probar UI; no acreditan persistencia. El antiguo test HU-12 de error de conexión usa `MockTransport` y mantiene su alcance. La batería backend conserva dos avisos de deprecación de pruebas anteriores (TestClient/httpx y el generador PDF de prueba); no son errores de compilación ni fallos de prueba. No se ejecutó Microsoft Foundry auténtico ni otro servicio de pago.

## 9. Preservación y PostgreSQL

Las firmas privadas previas de `.local/hu14-preservation.json`, `.local/hu14-demo-preservation.json` y la configuración local permiten comprobar valores originales completos. Las firmas no se regeneran después de los cambios para aparentar preservación.

Los 15 casos principales conservan UUID, código, fechas, estado y relaciones; no fueron procesados. Se recuperaron desde Azurite los ocho archivos originales verificando tamaño/SHA-256. Las cuatro cuentas, sus hashes Argon2id, roles, supervisores y archivo privado de contraseñas permanecen intactos. Las tablas de sesión son mutables por login/logout y se excluyen de la comparación histórica. Los 18 archivos de Contexto coinciden con sus firmas originales.

La demo conserva su esquema, cuatro usuarios y los 13 casos previos con todos sus valores originales e indicadores. Añade cinco casos HU-14 idempotentes mediante registro → proveedor controlado → normalización existente; nunca inserta prioridades en la UI. Su lectura mediante otra conexión PostgreSQL confirma estado, nivel, identidad y hash de respuesta original. Ejecutar nuevamente el preparador recupera los mismos casos; no sobrescribe resultados válidos.

Evidencias: [preservación](evidencias/hu14-preservation-verification.json), [identidades/archivos](evidencias/hu14-migration-verification.json), [casos demo y conexión nueva](evidencias/hu14-demo-verification.json), [servicios/versiones/Contexto](evidencias/verificacion-servicios.json).

## 10. Iniciar, detener y reproducir en Windows

Desde PowerShell:

```powershell
Set-Location 'C:\Users\PC\Desktop\TESIS APLICACION'
docker compose ps
# Solo si PostgreSQL/Azurite están detenidos:
docker compose up -d --wait
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini upgrade head
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini check
```

Reutilizar servidores activos. Si están detenidos, abrir terminales separadas:

```powershell
# Terminal principal backend:
.\.venv\Scripts\python.exe -m uvicorn app.main:create_app --factory --app-dir backend --host 127.0.0.1 --port 18080 --no-access-log
# Terminal frontend:
.\scripts\frontend.ps1 dev
# Terminal demo controlada (5176 / 18084):
.\.venv\Scripts\python.exe scripts/run-normalization-demo.py
```

URLs: principal http://127.0.0.1:5173/ingresar; demo http://127.0.0.1:5176/ingresar; readiness http://127.0.0.1:18080/health/ready. Usar 127.0.0.1 en ambas aplicaciones. Detener servidores con Ctrl+C en sus terminales; el runner de demo conserva esquema y objetos. Para detener servicios de datos conservando volúmenes: `docker compose stop`. No eliminar volúmenes ni regenerar `.env` o credenciales.

Preparación y pruebas de demostración:

```powershell
.\.venv\Scripts\python.exe scripts/verify-hu14-demo.py
.\.venv\Scripts\python.exe -m pytest -c backend/pyproject.toml backend/tests/test_priority.py -q
.\.venv\Scripts\python.exe scripts/run-auth-e2e.py --priority
.\scripts\frontend.ps1 test
.\scripts\frontend.ps1 build
```

La regresión completa usa `pytest -c backend/pyproject.toml backend/tests`, los modos del runner `--normalization`, sin modo, `--admin`, `--supervision`, `--responsive`, `--text`, `--url`, `--file`, `--context`, `--identity`, `--inference`, y `scripts/e2e.ps1`. Ejecutar los runners E2E secuencialmente porque comparten puertos 5174/18081/18083. `verify-demo-accounts.py` comprueba las cuatro cuentas con HTTP/Chromium sin imprimir contraseñas. La verificación final de esta instalación utiliza `verify-hu14-preservation.py`, `verify-hu14-migration.py`, `verify-foundation.py` y `verify-hu14-delivery.py`.

## 11. Guion reproducible ante el profesor

1. Abrir la demo 5176 e iniciar sesión como `demo.verificador@tp1.invalid`. Obtener la clave únicamente del archivo local `docs/local/ACCESOS_DEMO_LOCAL.txt`; no proyectarlo ni copiarlo a informes.
2. Mostrar que es un proveedor de prueba controlado. Abrir el JSON `hu14-demo-verification.json`, que contiene códigos y enlaces sin credenciales. Están preparados Alta, Media, Baja, pendiente e inválido.
3. Para enseñar el flujo de Alta desde cero: Nuevo análisis → registrar un **texto ficticio** que incluya `HU13_HIGH` → conservar código/fecha → Continuar al procesamiento → Solicitar procesamiento → comprobar normalización VALID y estado PERSISTED → Ver resultado del análisis. Mostrar Alta y leer el aviso de revisión humana. Recargar.
4. Abrir los casos preparados `HU13_MEDIUM` y `HU13_LOW`; mostrar Media/Baja sin mezcla. Reducir a 390 px y comprobar texto completo.
5. Copiar el código del caso Alta → Bandeja → Consultar código. Explicar que se consulta un caso propio, sin listado general. Mostrar su fila y misma prioridad → Abrir detalle del análisis → Ver resultado del análisis. Recargar Bandeja y Resultado.
6. Abrir el enlace del caso `HU14_PENDING`: código/contenido conservados y sin prioridad. Abrir `HU13_SCORE_BAD`: normalización INVALID, sin prioridad final aunque el raw controlado contenga HIGH. Volver al contenido o procesamiento.
7. Abrir «Inspeccionar campos técnicos de HU-13» con Tab/Enter; el score sigue disponible únicamente en esa inspección. No presentar un score porcentual de falsedad ni declarar HU-15 completada.
8. Ejecutar las pruebas específicas anteriores. Mostrar nueva conexión PostgreSQL y preservación en los JSON de evidencia. Cerrar sesión y mostrar que la API privada exige autenticación.

El runner conserva el límite local de consumo ya existente: máximo 20 solicitudes diarias del proveedor controlado de esta demo. Los casos preparados se reutilizan sin reenviar solicitudes; si se alcanza el límite al registrar muchos ejemplos nuevos, usar los existentes. No modificar contadores SQL ni activar servicios cloud para la exposición.

## 12. Versiones, límites y siguiente historia

Versiones verificadas en `verificacion-servicios.json`: Python 3.12.4, Node 24.22.1 portable, React 19.3.1, Vite 8.3.5, TypeScript 5.9.3, FastAPI 0.162.0, Pydantic 2.14.2, SQLAlchemy 2.1.8, Alembic 1.20.1 y Playwright 1.56.1. PostgreSQL 17.11 y Azurite 3.37.0 se mantienen en los volúmenes locales existentes; no se instalaron herramientas globales ni se cambiaron configuraciones permanentes de Windows.

**HU-06 PARCIAL:** Bandeja/Historial y acciones futuras. **HU-09 PARCIAL:** falta Azure Blob Storage cloud auténtico. **HU-12 PARCIAL:** falta una invocación autorizada y genuina a Foundry. El proveedor controlado demuestra integración, normalización y presentación, no calidad científica del modelo ni una inferencia real de Phi-4-mini-instruct. No se crearon recursos cloud ni se publicará el repositorio.

Para HU-15, previa autorización: leer sus criterios exactos, conservar el score entero HU-13 como fuente única, definir la semántica de priorización sin porcentajes de falsedad, aplicar la misma elegibilidad/propiedad y comprobar coherencia con las vistas. Este trabajo no se inició. Indicadores formales, reintentos, listado/filtros y revisión editorial siguen fuera de HU-14.
