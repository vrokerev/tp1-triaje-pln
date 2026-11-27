# Actualizacion vigente: cierre integral HU-01 a HU-15

**HU-15 permanece COMPLETADA.** La tabla general reutiliza el score persistido, distingue cero valido de ausencia y conserva las vistas anteriores.

[Cierre integral, matrices y evidencia vigente](CIERRE_INTEGRAL_HU01_HU15.md). Bateria: 892 aprobadas (542 backend, 164 frontend, 186 Chromium). Los informes siguientes conservan el alcance y resultados de su fecha.

## Documentacion historica conservada

# Entrega HU-15 · Visualización de score de priorización

Fecha: 5 de noviembre de 2026, America/Bogota. Proyecto: `C:\Users\PC\Desktop\TESIS APLICACION`.

**HU-15 COMPLETADA.** Cuatro criterios originales y tres escenarios verificados. Regresión final: **838 pruebas aprobadas**, cero fallos y cero pendientes de ejecución. No se implementa HU-16 ni ninguna historia posterior. HU-06, HU-09 y HU-12 conservan estado PARCIAL.

## Fuente, alcance y verificación inicial

Se leyó íntegramente HU-15 de `Contexto/HU_TP1_30_Historias_Usuario.docx`, sin modificarlo. Nombre exacto: **Visualización de score de priorización**. Sprint 2, prioridad Alta, 3 SP, vistas Resultado/Bandeja; rol Verificador.

> Como verificador, quiero consultar el score de priorización de un análisis, para ordenar mi atención sin confundir el valor con la probabilidad de falsedad.

Se revisaron Memoria, Capstone, arquitectura, modelo Analysis, prototipo/plugin Figma y las implementaciones HU-12/13/14. El [plan previo](PLAN_HU15.md) registra la matriz antes de modificar código. Se verificó Git limpio en `31f76ec`, Docker/PostgreSQL/Azurite/API/Vite y demo activos; se reutilizaron. Se capturaron firmas privadas previas de cuentas/configuración, 15 casos principales y 18 casos demo. Las 188 evidencias originales del commit se conservan byte por byte en [baseline-hu14](evidencias/baseline-hu14).

La línea base terminó con **762 pruebas aprobadas**, compilación y cuatro cuentas verificadas. Se corrigió una carrera del test antiguo HU-12 que consultaba la API antes de terminar el POST de logout: ahora espera respuesta 204 y pantalla de login antes de exigir 401. No se cambió autenticación ni se debilitó el rechazo. Se conserva el XML inicial fallido en `hu15-baseline-logout-race.xml`, explícitamente histórico y excluido del total actual. [Verificación inicial](evidencias/hu15-baseline-verification.json).

## Criterios originales y escenarios Gherkin

| Criterio original | Implementación / prueba | Estado específico |
|---|---|---|
| CA01 El resultado muestra el score como valor entre 0 y 100 cuando existe una respuesta válida. | Número exacto «N de 100», incluidos 0/1/75/99/100. PostgreSQL/FastAPI y Chromium reales. | Cumplido |
| CA02 El score visualizado coincide con el valor normalizado y almacenado por el backend. | Proyección de Analysis y componente compartido en Resultado, detalle y fila individual. Nueva conexión DB, recargas y conservación. | Cumplido |
| CA03 La interfaz aclara que el score indica priorización y no porcentaje de falsedad ni certeza factual. | Explicación visible, escala textual, semántica accesible; sin símbolo porcentual, umbrales ni medida de certeza. | Cumplido |
| CA04 No se presenta un score numérico definitivo cuando falta un resultado validado. | Puntaje nulo/disponibilidad falsa; no se crea 0 por defecto. Estados y fallos probados con DB real y UI. | Cumplido |

| Escenario original | DADO | CUANDO | ENTONCES | Evidencia |
|---|---|---|---|---|
| 1. Score válido | existe un análisis validado con score 75 | consulto su resultado | se muestra el valor 75 con una explicación de su significado de priorización | Fixture HTTP controlado, normalización/COMMIT y captura score-75; lectura API/DB. |
| 2. Resultado pendiente | un análisis sigue en procesamiento | abro su vista de resultados | no se presenta un score final inexistente | PENDING y casos sin resultado elegible; sin output numérico. |
| 3. Consistencia del dato | un análisis validado aparece en dos vistas | consulto el score en ambas | el valor mostrado es coherente con el registro del análisis | Fila real → detalle → Resultado, mismo 75, código/fecha y recargas. |

La consulta individual existente satisface la consistencia entre vistas sin crear un listado general. No se implementan ordenamiento, filtros, contadores, asignaciones ni HU-19/HU-20. La pantalla sigue identificando expresamente la consulta exacta de un caso propio.

## Implementación y archivos

No se añadieron librerías, tablas ni migraciones. Sigue vigente `0008_indicator_order`. Se conserva el campo `Analysis.priority_score`, sus restricciones, normalización e inmutabilidad. Los archivos productivos `normalization.py` y `priority.py` de HU-13/HU-14 permanecen sin cambios respecto de `31f76ec`.

| Archivo | Responsabilidad |
|---|---|
| `backend/app/inference/score.py` (nuevo) | `ScoreValue` entero estricto 0..100, contrato de presentación y proyección de lectura; reutiliza la elegibilidad HU-14. |
| `backend/app/inference/schemas.py` | Añade contrato a estado/resultado técnico y normalizado; score normalizado no nullable y estricto. |
| `backend/app/inference/normalization_service.py` | Únicamente amplía **get_result** con proyección de score; no modifica la función de normalización ni sus escrituras. |
| `backend/app/inference/service.py` | Incorpora proyección en snapshot del caso sin consulta extra ni llamadas al proveedor. |
| `backend/app/contents/schemas.py`, `service.py` | Mismo score elegible en detalle y referencia por código; ampliación aditiva de DTO. |
| `frontend/src/PriorityScore.tsx` (nuevo) | Número exacto, escala, significado y estado no disponible; admite 0 y rechaza datos de presentación malformados sin corregirlos. |
| `NormalizedResult.tsx`, `ContentDetail.tsx`, `AnalysisLookup.tsx`, `content-api.ts` | Integran el componente y tipos reutilizando la respuesta ya consultada. No incorporan llamadas nuevas. |
| `frontend/src/styles.css` | Presentación neutra, texto legible y adaptación, sin color dependiente del valor ni animaciones. |
| `backend/tests/test_score.py` (nuevo) | 29 pruebas con DB real y proveedor externo controlado; límites, estados, permisos y conservación. |
| `frontend/tests/PriorityScore.test.tsx` (nuevo) | 27 pruebas de componente/integración UI con dobles HTTP explícitos. |
| `tests/e2e/score.spec.ts`, `tests/playwright.score.config.ts` (nuevos) | 20 pruebas Chromium en cinco anchos, 30 capturas y accesibilidad básica. |
| `scripts/run-auth-e2e.py`, `scripts/hu12_fixture.py` | Modo `--score` y fixtures explícitos 0/1/75/99/100 en proveedor HTTP de pruebas aisladas. No son un algoritmo de producción. |
| `scripts/verify-hu15-demo.py` (nuevo) | Solo consulta los cinco casos existentes: GET más login/logout; cero registros/normalizaciones/procesamientos. |
| `scripts/verify-hu15-preservation.py`, `verify-hu15-migration.py`, `verify-hu15-delivery.py` (nuevos) | Preservación, archivos reales, consolidación XML/capturas/secretos conocidos. |
| `backend/tests/test_analysis_identity.py`, `test_priority.py` | Actualizan únicamente el contrato mínimo por código: ahora se permite el score validado, sin raw/explicación/indicadores. |
| `tests/e2e/inference.spec.ts` | Corrige la sincronización de logout descubierta en la línea base. |
| `scripts/verify-foundation.py`, `README.md`, `docs/ENTREGA_HU06.md` | Actualizan alcance/procedimientos conservando historias parciales. |
| `docs/ESTADO_GLOBAL_HU01_HU15.md` (nuevo) | Estado exacto del bloque, pendientes, riesgos y guion general. |

## Contrato, endpoints y fuente única

Se reutilizan GET `/api/v1/analyses/{id}/normalized-result`, `/api/v1/analyses/{id}/status`, `/api/v1/analyses/by-code/{code}` y `/api/v1/contents/{id}`. No se crean endpoints ni escrituras nuevas. La proyección aditiva es:

```typescript
{
  score_available: boolean;
  priority_score: number | null; // entero estricto 0..100 en Pydantic; nunca coerción
  score_message: string;
}
```

En el resultado normalizado, `priority_score` continúa siendo obligatorio y no nulo. En consultas de estado, detalle o código es nulo si no hay resultado elegible. La proyección reutiliza `priority_presentation(case)` y exige VALID/PERSISTED, además de entero real 0..100. No duplica el score almacenado, no extrae números de explicaciones y no corrige datos inválidos. PostgreSQL mantiene su columna entera y CHECK 0..100; HU-13 permanece a cargo de validar JSON y persistir atómicamente.

La prioridad y el puntaje son independientes. Los fixtures HIGH/0 y LOW/100 verifican que el frontend y el backend presentan ambos valores sin inventar umbrales. Cero es un número disponible válido cuando el backend lo habilita; null significa ausencia. No se usa `if (score)` ni un default numérico.

Se mantienen sesiones HttpOnly, Argon2id, permisos exclusivos de Verificador, ambas relaciones de propiedad, validación UUID/código, errores 401/403/404 seguros y no-store. La referencia por código solo añade los tres campos de score; no expone texto completo, explicación, indicadores ni respuesta raw. POST `/run` y `/normalize` siguen rechazando campos extra del navegador; no existe edición pública del resultado.

## Semántica y estados

La UI dice: **«Puntaje de priorización: N de 100»** y muestra: «Este puntaje ayuda a ordenar la atención de revisión periodística. No representa una probabilidad o porcentaje de falsedad ni certeza factual. Requiere revisión humana».

Es un puntaje relativo de atención, no un porcentaje, probabilidad calibrada, confianza científica, veredicto ni evidencia de veracidad. Una validación estructural correcta no demuestra exactitud del razonamiento del proveedor. No se cambió el modelo ni se evaluó científicamente su calidad.

| Estado real | Presentación |
|---|---|
| PENDING | Sin puntaje validado disponible; ausencia no equivale a cero. |
| REQUESTED/RUNNING | Sin puntaje final hasta tener normalización y persistencia. |
| RESPONSE_RECEIVED sin normalizar | Transporte recibido no equivale a resultado validado. |
| INVALID/ERROR | Score nulo, caso conservado; se mantienen errores y acciones existentes de procesamiento. |
| FAILED/INTERRUPTED | Sin valor predeterminado ni número final. |
| VALID con negocio distinto de PERSISTED | No elegible; tampoco se presenta un score legado almacenado. |
| VALID/PERSISTED y entero 0..100 | Número exacto, incluidos 0 y 100. |

Resultado conserva código/fecha/estado, prioridad HU-14, puntaje HU-15 y navegación al original/procesamiento. El JSON de HU-13 sigue en el desplegable técnico con score, indicadores, explicación, modelo/prompt y hash; el raw permanece disponible mediante su consulta técnica existente. No se implementan indicadores explicativos formales de HU-16.

## Pruebas y evidencia

| Batería | Resultado disponible |
|---|---|
| Backend HU-15 | 29 aprobadas contra PostgreSQL real y proveedor HTTP controlado. |
| Backend completo | **508 aprobadas**, incluidas las 29 nuevas. |
| Frontend completo | **159 aprobadas**, incluidas 27 nuevas. |
| Chromium HU-15 | **20 aprobadas**, cuatro recorridos por cada ancho. |
| Chromium regresión anterior | **151 aprobadas nuevamente**; junto con HU-15 suman **171 Chromium**. |
| TypeScript/Vite, Ruff, compileall | Aprobados. |
| Alembic upgrade/check | Aprobados, sin operaciones nuevas; head `0008_indicator_order`. |

No sumar otra vez los subconjuntos HU-15 a sus baterías completas. El consolidado final de **838 pruebas** queda en `evidencias/hu15-verificacion.json`; los XML de baterías completas y subconjunto backend corresponden a ejecuciones reales. El XML del hallazgo inicial de logout es histórico y no forma parte de ese total.

Cobertura de las 40 comprobaciones solicitadas: enteros 0/1/75/99/100; nueva conexión DB y recargas; tres vistas/código/fecha; HIGH bajo/LOW alto sin recálculo; estados PENDING/REQUESTED/RUNNING/RESPONSE_RECEIVED/INVALID/ERROR/FAILED/INTERRUPTED; rechazo de -1,101,decimal,float,string,bool/null por HU-13; ausencia de defaults/porcentajes; explicación humana; accesibilidad/contraste/móvil; raw/indicadores/score/UUID conservados; proveedor sin nuevas llamadas en GET; sesión/roles/IDOR/no-store; regresión y demo existente.

Las pruebas de persistencia usan PostgreSQL y COMMIT reales. Las de estados históricos insertan fixtures explícitos solamente en el esquema efímero de test. El único proveedor de inferencia en las integrales es el doble HTTP de loopback. Las unidades React usan dobles HTTP para comportamiento de UI, no para probar persistencia. Se conserva el antiguo MockTransport HU-12 para error de conexión, con su alcance original. Los dos avisos de deprecación de backend anteriores no son fallos ni errores de compilación. No se ejecutó Foundry auténtico.

## Responsive, accesibilidad y capturas

Se verifica Chromium a **360, 390, 768, 1280 y 1440 px**. `<output>` tiene nombre accesible «Puntaje de priorización», número exacto y escala textual; no depende de color/barra. Al ser un dato estático, no introduce un Tab innecesario. Los enlaces y el desplegable técnico conservan teclado, foco visible y acciones de al menos 44 px; se prueban Tab/Shift+Tab/Enter y foco de al menos 2 px (estilo 3 px). Contraste texto/fondo medido ≥4.5:1, sin recorte del código/número ni desbordamiento horizontal.

Las 30 capturas abarcan 0/75/100, fila individual, pendiente e inválido en cinco anchos. Ejemplos: [0 móvil](evidencias/hu15-score-0-360.png), [75 móvil](evidencias/hu15-score-75-390.png), [100 tablet](evidencias/hu15-score-100-768.png), [75 escritorio](evidencias/hu15-score-75-1280.png), [consulta individual](evidencias/hu15-consulta-individual-390.png), [pendiente](evidencias/hu15-pendiente-1280.png), [inválido](evidencias/hu15-invalido-1440.png). Se revisaron visualmente capturas reales representativas de los cinco anchos, además de las aserciones; `hu15-visual-review.json` identifica los PNG abiertos y sus hashes. No se afirma una auditoría WCAG integral ni validación con usuarios HU-30.

## Demo y preservación

Se conservan las cuatro cuentas y sus contraseñas/roles/relaciones, los 15 casos principales, sus ocho objetos originales y los 18 casos previos de la demo, con identidad/fechas/raw/normalización/indicadores completos. Las firmas previas viven exclusivamente en `.local`; no se regeneran después para afirmar preservación. Los 18 documentos/archivos de Contexto siguen intactos. Las sesiones son mutables por login/logout y se excluyen de las firmas históricas.

`verify-hu15-demo.py` lee los cinco casos HU-14 ya preparados y compara score de API con otra conexión PostgreSQL. **No llama a `/run`, `/normalize` ni registra casos**, por lo que no consume solicitudes adicionales del proveedor de la demo. [Evidencia de consultas/DB](evidencias/hu15-demo-verification.json), [preservación](evidencias/hu15-preservation-verification.json), [identidades y lectura real de ocho archivos](evidencias/hu15-migration-verification.json).

| Código demo existente | Estado | Prioridad | Puntaje |
|---|---|---|---|
| AN-000000000014 | PERSISTED/VALID | Alta | 83 de 100 |
| AN-000000000015 | PERSISTED/VALID | Media | 50 de 100 |
| AN-000000000016 | PERSISTED/VALID | Baja | **0 de 100**, disponible |
| AN-000000000017 | PENDING/NOT_STARTED | No disponible | No disponible, distinto de cero |
| AN-000000000018 | FAILED/INVALID | No disponible | No disponible |

Estos datos son ficticios y controlados. El score 75, el extremo 100 y las combinaciones HIGH/0/LOW/100 se demuestran automáticamente en pruebas aisladas y sus capturas, no agregando casos al esquema persistente ni sobrescribiendo resultados existentes.

## Comandos exactos en Windows

Desde PowerShell en la raíz:

```powershell
Set-Location 'C:\Users\PC\Desktop\TESIS APLICACION'
docker compose ps
# Solo si están detenidos:
docker compose up -d --wait
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini upgrade head
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini check
```

Reutilizar procesos activos. Si están detenidos, en terminales separadas:

```powershell
# Backend principal:
.\.venv\Scripts\python.exe -m uvicorn app.main:create_app --factory --app-dir backend --host 127.0.0.1 --port 18080 --no-access-log
# Frontend principal:
.\scripts\frontend.ps1 dev
# Demo controlada persistente, 5176/18084:
.\.venv\Scripts\python.exe scripts/run-normalization-demo.py
```

Principal http://127.0.0.1:5173/ingresar; demo http://127.0.0.1:5176/ingresar; readiness http://127.0.0.1:18080/health/ready. Ctrl+C detiene cada proceso/runner propio y conserva datos de demo. `docker compose stop` detiene PostgreSQL/Azurite conservando volúmenes. No borrar volúmenes ni cambiar claves para detenerlo.

Pruebas para el profesor, sin editar PostgreSQL:

```powershell
.\.venv\Scripts\python.exe scripts/verify-hu15-demo.py
.\.venv\Scripts\python.exe -m pytest -c backend/pyproject.toml backend/tests/test_score.py -q
.\.venv\Scripts\python.exe scripts/run-auth-e2e.py --score
.\scripts\frontend.ps1 test
.\scripts\frontend.ps1 build
```

El pytest específico cubre extremos/rechazos/persistencia y permisos. La regresión completa es `pytest -c backend/pyproject.toml backend/tests`, los modos `--score`, `--priority`, `--normalization`, sin modo, `--admin`, `--supervision`, `--responsive`, `--text`, `--url`, `--file`, `--context`, `--identity`, `--inference`, y `scripts/e2e.ps1`. Ejecutar suites E2E secuencialmente por los puertos compartidos 5174/18081/18083. Para este equipo: verificadores de preservación/migración HU-15, foundation, demo-accounts y delivery. No reconstruir firmas de preservación en otra instalación para aparentar una comparación histórica.

## Guion de sustentación

1. Abrir demo 5176 y acceder como Verificador. Contraseña solo en `docs/local/ACCESOS_DEMO_LOCAL.txt`; no proyectar el archivo ni incluirla en informes.
2. Abrir los enlaces del JSON de demo o consultar los códigos de la tabla. Mostrar código/fecha, prioridad y puntaje del caso Alta: **83 de 100**. Explicar atención relativa y leer el aviso, sin interpretarlo como falsedad ni certeza.
3. Recargar; abrir Media/50 y Baja/0. Señalar que **cero sí es válido**. El nivel y el número se conservan de forma independiente; las pruebas HIGH/0 y LOW/100 lo demuestran.
4. Copiar código → Bandeja → consulta exacta → fila → detalle → Resultado. Mostrar mismo puntaje, fecha y código, con recargas. No presentar un listado general.
5. Consultar PENDING e INVALID: ausencia de puntaje no significa cero; el contenido e identidad se conservan. Volver al original/procesamiento.
6. Abrir inspección técnica con teclado y comparar el mismo `priority_score`; explicar que el JSON estructuralmente válido no acredita veracidad. Los indicadores continúan como inspección técnica HU-13, sin HU-16.
7. Ejecutar pytest y E2E específicos para mostrar 0/100, score 75, rechazos, independencia y persistencia real. Mostrar que el verificador de demo hizo cero registros/procesamientos y preservó los 18 casos.
8. Cerrar sesión y demostrar rechazo de API privada. Presentar el informe global con las tres historias parciales, sin afirmar 15/15 ni uso auténtico de Foundry.

## Límites y pendientes del bloque

HU-06 permanece PARCIAL por acciones/tablas futuras de Bandeja/Historial; HU-09 por Azure Blob cloud auténtico; HU-12 por invocación genuina y autorizada a Foundry. No se ejecutaron servicios facturables ni se cambió Phi-4-mini-instruct. No hay calibración demostrada, prueba científica del score, validación con periodistas ni auditoría independiente integral de seguridad.

Versiones se mantienen: Python 3.12.4, FastAPI 0.162.0, Pydantic 2.14.2, SQLAlchemy 2.1.8, Alembic 1.20.1, PostgreSQL 17.11, Azurite 3.37.0, Node portable 24.22.1, React 19.3.1, Vite 8.3.5, TypeScript 5.9.3 y Playwright 1.56.1. Sin instalaciones globales ni configuración permanente de Windows.

El [estado global HU-01..15](ESTADO_GLOBAL_HU01_HU15.md) detalla criterios pendientes, evidencia local/controlada/cloud ausente, riesgos, próximos pasos y recorrido general. Este incremento se detiene en HU-15; cualquier historia posterior o consumo cloud requiere autorización adicional.
