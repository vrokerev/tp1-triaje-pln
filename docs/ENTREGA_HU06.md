# Actualizacion vigente: cierre integral HU-01 a HU-15

**HU-06 COMPLETADA en el cierre integral del 6 de noviembre de 2026.** Bandeja/Historial consultan casos propios reales mediante API paginada; tablas, acciones y cinco anchos comprobados. La cronologia de registros no inventa revisiones ni completa HU-25.

[Cierre integral, matrices y evidencia vigente](CIERRE_INTEGRAL_HU01_HU15.md). Bateria: 892 aprobadas (542 backend, 164 frontend, 186 Chromium). Los informes siguientes conservan el alcance y resultados de su fecha.

## Documentacion historica conservada

# Entrega HU-06 — Interfaz web adaptable

Fecha: 4 de noviembre de 2026, America/Bogota. Proyecto: `C:\Users\PC\Desktop\TESIS APLICACION`.

**Estado: PARCIAL.** Se completó el trabajo de presentación, navegación y adaptación autorizado, manteniendo HU-01 a HU-05 reales. No se declara DONE: faltan acciones esenciales de vistas posteriores y el escenario original E3 de consultar registros/acciones de Bandeja o Historial reales.

**Actualización tras HU-07:** el formulario de texto de Nuevo análisis, su registro en FastAPI/PostgreSQL, la confirmación, el detalle privado y la continuación al estado pendiente ya son funcionales. HU-06 sigue PARCIAL por Bandeja/Historial y las acciones posteriores. Los resultados de 156 pruebas siguientes corresponden a la entrega original HU-06; la entrega HU-07 actualiza el total a 200. Véase [ENTREGA_HU07.md](ENTREGA_HU07.md).

**Actualización HU-14:** Resultado, detalle y la fila de consulta privada por código presentan la misma prioridad persistida. Esto aporta evidencia de navegación adaptable, pero **HU-06 permanece PARCIAL** por los escenarios de Bandeja/Historial y acciones posteriores pendientes. No se implementó un listado general. Véase [ENTREGA_HU14.md](ENTREGA_HU14.md).

**Actualización HU-15:** el puntaje persistido se presenta junto a la prioridad en Resultado, detalle y fila individual. HU-06 sigue **PARCIAL**: no se implementaron listados ni acciones generales de Bandeja/Historial. Véase [ENTREGA_HU15.md](ENTREGA_HU15.md).

## Resumen y verificación inicial

Se comprobó Git limpio con `398e814`. Docker Engine 28.1.1, PostgreSQL/Azurite, FastAPI 18080 y Vite 5173 ya funcionaban y se reutilizaron, sin procesos duplicados ni reinicios/eliminaciones. `/health/ready` respondió ready. Antes de modificar el frontend se repitieron las **121 pruebas previas**: 81 backend, 18 frontend y 22 E2E, todas aprobadas. Las cuatro cuentas demo pasaron login HTTP/Chromium, permisos, logout y revocación sin reset de contraseñas.

Se leyó HU-06 completa y se revisaron sus cuatro criterios y tres escenarios. También Memoria, Capstone y sus figuras de las ocho vistas (imágenes 9 y 10 del DOCX Capstone), modelo lógico y el directorio del plugin Figma. El plugin conecta frames; no se trató como frontend ni como exportación de componentes. La interpretación previa consta en `ALCANCE_HU06.md`, creada antes de modificar la interfaz.

Se conservan la estructura de prototipo —sidebar oscura, encabezado claro, paneles blancos, acento azul y orden de vistas— y las funciones reales. No se copiaron métricas, noticias, códigos de análisis ni scores ilustrativos del prototipo.

## Cambios arquitectónicos

El backend, sus endpoints, autorización, modelos, dependencias y migraciones no cambiaron. Se mantiene `0002_auth_sessions`; `alembic check` pasa. Se conservan React, Vite, TypeScript y React Router, sin nuevas librerías UI o gestores de estado.

Se extrajo un layout reutilizable; los tres perfiles usan la misma estructura. El proveedor de sesión existente y la protección de rutas siguen en `auth.tsx`, y FastAPI continúa validando permisos y el rol vigente. Las cinco nuevas rutas comunes son presentaciones sin datos ni operaciones de negocio; comprobar una sesión válida para abrirlas no concede permisos sobre futuros análisis.

Componentes creados:

| Componente/archivo | Responsabilidad |
|---|---|
| `frontend/src/ui/AppLayout.tsx` | Sidebar, encabezado, sesión, navegación activa, enlace para saltar al contenido y menú móvil |
| `frontend/src/ui/Confirmation.tsx` | Diálogo de confirmación común para roles y supervisores; foco inicial en Cancelar, Escape seguro y retorno de foco |
| `frontend/src/ui/dialogFocus.ts` | Recorrido circular Tab/Shift+Tab de diálogos |
| `frontend/src/ui/PendingView.tsx` | Presentación declaradamente pendiente de Bandeja/Nuevo/Procesamiento/Resultado/Historial/Supervisión |
| `frontend/src/ui/ui.css` | Variables visuales, tipografía, paneles, controles, foco y breakpoints compartidos |

Archivos existentes modificados: `frontend/src/App.tsx` (rutas), `auth.tsx` (integra layout/vistas), `Administration.tsx` y `Supervision.tsx` (confirmaciones y lecturas cancelables), `frontend/tests/setup.ts` (doble JSDOM de dialog), `frontend/tests/Supervision.test.tsx` (mensaje largo). No se reescribió la lógica de negocio administrativa.

Pruebas/herramientas nuevas: `frontend/tests/responsive.test.tsx`, `tests/e2e/responsive.spec.ts`, `tests/playwright.responsive.config.ts`, `scripts/verify-hu06-preservation.py` y `scripts/verify-hu06-delivery.py`. Se amplió `scripts/run-auth-e2e.py` con `--responsive` y se actualizó el alcance de `verify-foundation.py`. README, este informe y las evidencias se actualizaron.

## Ocho vistas y funciones reales frente a pendientes

| Vista | Implementado realmente | Pendiente, identificado en pantalla |
|---|---|---|
| Inicio / login | Formulario accesible, validación y autenticación PostgreSQL, sesión y logout; Inicio autenticado y accesos de navegación | No se simulan nuevas operaciones |
| Bandeja | Layout, encabezado, navegación y estructura de columnas adaptable | Consulta de análisis, búsqueda, filtros, orden y contadores |
| Nuevo análisis | HU-07/08/09: Texto, Enlace y Archivo/imagen funcionales localmente, extracción segura/OCR, almacenamiento Azurite, registro/caso pendiente con contexto opcional HU-10, consulta/descarga privada y recarga | Ejecución de PLN y acciones de historias posteriores pendientes; Azure cloud HU-09 CA02 pendiente |
| Procesamiento | Panel de estado vacío explícito; navegación | Seguimiento real; no hay spinner/progreso ni transición automática ficticios |
| Resultado | Panel vacío de recomendación/evidencia | PLN, prioridad, score, explicación, indicadores y decisiones editoriales |
| Historial | Panel y estructura prevista de columnas | Consulta de versiones/eventos de un análisis real |
| Supervisión | Área autenticada exclusiva de Supervisor/Editor y presentación de equipo/asignaciones | Casos, carga de equipo, asignaciones y revisión operativa |
| Administración | Consulta de usuarios, roles, último ADMIN, historial de roles, jerarquía y persistencia existentes | Métricas y auditoría completa de historias posteriores |

Las seis presentaciones pendientes muestran **«Funcionalidad pendiente de implementación»** y explicación. Las tablas vacías no afirman que se haya consultado una colección real; indican «Consulta pendiente de implementación. No se han cargado registros». Las acciones futuras no son botones operativos. Se eliminan los valores ilustrativos del diseño fuente de esta entrega de software.

## Matriz de rutas y roles

V = Verificador; S = Supervisor/Editor; A = Administrador.

| Ruta | Sin sesión | V | S | A | Naturaleza |
|---|---|---|---|---|---|
| `/`, `/ingresar` | Login | Redirige a su área | Redirige a su área | Redirige a su área | Autenticación real |
| `/inicio` | Redirige a login | Sí | Sí | Sí | Inicio autenticado común |
| `/verificacion` | Login | Sí | Denegado | Denegado | Compatibilidad de área HU-03 |
| `/bandeja`, `/nuevo-analisis`, `/procesamiento`, `/resultado`, `/historial` | Login | Presentación | Presentación | Presentación | Sin datos ni API de negocio futura |
| `/supervision` | Login | Denegado | Sí | Denegado | Área S real; operaciones de casos pendientes |
| `/administracion` | Login | Denegado | Denegado | Sí | HU-04 y HU-05 reales |
| `/estado` | Diagnóstico | Diagnóstico | Diagnóstico | Diagnóstico | Pantalla técnica auxiliar HU-01/02 |
| Ruta desconocida | Login | Área propia vía login | Área propia vía login | Área propia vía login | Sin página operativa inexistente |

No se inventaron permisos futuros: abrir un placeholder común es una decisión provisional de presentación, no una autorización para registrar/leer/modificar análisis. Las rutas restringidas actuales siguen comprobándose mediante `/api/v1/access/{rol}` y las operaciones administrativas mantienen sus validaciones en FastAPI. Se probaron URLs directas, GET/PATCH no autorizados y sesiones cerradas. No hay endpoints nuevos.

## Responsive y accesibilidad

- Escritorio: sidebar persistente y navegable, encabezado con título/rol/logout, área de contenido flexible `minmax(0,1fr)`.
- Hasta 900 px: menú móvil de diálogo nativo; control Menú con aria-expanded/aria-controls, cierre explícito/Escape, foco inicial y recorrido de teclado. Se cierra al navegar y al volver a escritorio.
- Hasta 540 px: encabezado en filas, formularios y accesos en una columna, confirmaciones apiladas; no se ocultan títulos, roles ni logout.
- Foco visible, enlace «Saltar al contenido», regiones de navegación, labels y estados aria-live existentes. Confirmaciones con título/descripción accesibles, foco en Cancelar, Escape bloqueado mientras guarda y retorno al control de origen.
- Botones/links de navegación/selectores con altura mínima de 44 px; inputs de login de 46 px y fuente 16 px.
- Tablas operativas dentro de contenedores con scroll horizontal y tabIndex, consultables con teclado y ratón/táctil. Se verificó desplazamiento hasta la última columna. No se fuerza una tabla grande a desbordar la página.
- Correos extensos, UUID y mensajes se ajustan con overflow-wrap; se probó una cuenta técnica con correo largo solo en esquema E2E. Un test unitario identificado verifica un mensaje de conflicto largo completo.

Resoluciones verificadas: **360, 390, 768, 1280 y 1440 px**. Además se ejecutó la misma matriz con viewport CSS 720×480 y deviceScaleFactor 2, equivalente al reflujo de una ventana 1440×960 al 200 %. **No se afirma haber cambiado ni verificado el zoom nativo del navegador**: es una comprobación equivalente de reflujo en Chromium headless, con esa limitación explícita.

## Matriz de cumplimiento de los criterios originales

Descripción original: «Como usuario del sistema, quiero utilizar las pantallas principales desde un equipo de escritorio o un dispositivo móvil, para realizar mis tareas sin perder acceso a controles importantes».

| CA literal | Evidencia actual | Estado honesto |
|---|---|---|
| CA01: Las vistas previstas —Inicio, Bandeja, Nuevo análisis, Procesamiento, Resultado, Historial, Supervisión y Administración— se adaptan al tamaño de pantalla. | Ocho presentaciones renderizadas; cinco anchos y reflujo equivalente; 16 capturas escritorio/móvil | Cumplido para la presentación de las ocho vistas; no implica negocio futuro implementado |
| CA02: Los formularios y acciones esenciales permanecen accesibles sin superposición de componentes. | Login, logout, roles, último ADMIN, jerarquía y, con HU-07, registro/consulta de texto real con confirmación y recarga, probados en cinco anchos | **Parcial**: Nuevo análisis/texto ya funcional; acciones de Bandeja, Historial y otras historias siguen pendientes |
| CA03: Las tablas extensas disponen de una adaptación o desplazamiento que permite consultar sus datos. | Tablas administrativas reales desplazables, incluidas última columna y acciones; estructuras futuras también desplazables | **Parcial**: cobertura real en Administración; falta consultar datos reales de Bandeja/Historial |
| CA04: La navegación mantiene una estructura coherente y legible entre escritorio y móvil. | Layout compartido, sidebar/menú, navegación por teclado/rol y rutas comunes/restringidas, recarga/URL directa | Cumplido para la navegación implementada |

No se redujeron criterios para declarar DONE. Para cerrar CA02/CA03 y la HU completa, integrar las acciones/consultas de las HU posteriores en las vistas ya preparadas y repetir la matriz sobre datos/operaciones reales. Las limitaciones se conocen desde `ALCANCE_HU06.md`.

## Escenarios Gherkin originales

| Escenario | DADO / CUANDO / ENTONCES originales | Evidencia y límite |
|---|---|---|
| E1 — Vista de escritorio | abro una pantalla del sistema en un navegador de escritorio / navego entre los módulos permitidos / los menús, formularios y acciones se muestran y funcionan | Login/roles/jerarquía/logout y HU-07 registro/consulta de texto pasan en 1280/1440. Otras pantallas siguen pendientes. **Cobertura parcial del escenario en todas las vistas** |
| E2 — Vista móvil | abro la misma pantalla en un navegador móvil / consulto el contenido y utilizo una acción principal / puedo completar la interacción sin que los controles queden ocultos | Login, roles, jerarquía y HU-07 registro/consulta/recarga de texto pasan a 360/390 y 768. La matriz anterior de reflujo se conserva. **Parcial para las acciones principales de vistas futuras** |
| E3 — Tabla con varias columnas | consulto una bandeja o historial desde una pantalla estrecha / reviso los registros y sus acciones / puedo acceder a todas las columnas o sus equivalentes adaptados | La adaptación de tablas se verifica en Administración real, pero **el escenario original sigue pendiente**: faltan Bandeja/Historial de análisis con registros/acciones implementados. Un placeholder no lo sustituye |

Las pruebas E2E aprobadas comprueban el alcance que existe; no convierten los escenarios pendientes en aprobados por simulación.

## Resultados de pruebas finales

| Suite | Aprobadas | Fallos/skips | Evidencia |
|---|---:|---:|---|
| Backend completo HU-01..05 | 81 | 0 | `evidencias/backend-tests.xml` |
| Frontend completo | 29 (18 previas + 11 HU-06) | 0 | `evidencias/frontend-tests.xml` |
| E2E fundamentos | 2 | 0 | `evidencias/e2e-tests.xml` |
| E2E HU-03 | 8 | 0 | `evidencias/hu03-e2e-tests.xml` |
| E2E HU-04 | 6 | 0 | `evidencias/hu04-e2e-tests.xml` |
| E2E HU-05 | 6 | 0 | `evidencias/hu05-e2e-tests.xml` |
| E2E HU-06 | 24 (4 recorridos × 6 configuraciones) | 0 | `evidencias/hu06-e2e-tests.xml` |
| **Total** | **156** | **0** | 35 pruebas nuevas frente a 121 |

Las nuevas E2E prueban: ocho vistas, navegación/recarga, límites futuros, menú/sidebar, teclado, Tab/Shift+Tab/Escape, foco inicial/retorno, scroll de tabla, cambios de roles y supervisores persistidos, último ADMIN, logout, URLs sin sesión y permisos de los tres roles. El listado de prueba contiene un correo largo y una cuenta inactiva identificados como fixtures, nunca usuarios principales añadidos.

No se interceptan respuestas para acreditar autenticación, backend, autorización o persistencia. Se usan PostgreSQL/FastAPI y Chromium reales en esquemas/servidores propios. Solo las pruebas unitarias React usan dobles de presentación; JSDOM no implementa foco/modal nativo y se proporciona un doble de dialog exclusivamente para esos tests. El comportamiento real se verifica con Chromium.

Otros checks aprobados: TypeScript y build Vite, Ruff de backend/herramientas, compileall, `alembic check`, HTTP 200 frontend/salud, conservación de datos y archivo privado, revisión de secretos, SHA-256 de los 18 archivos de Contexto. No se añadieron migraciones ni dependencias. Advertencias previas de TestClient/HTTPX y variables de color de Node no causan fallos.

## Capturas verificables revisadas

Se revisaron las ocho vistas en ambos tamaños, no solo su presencia en el DOM. Los hashes de cada archivo constan en `evidencias/hu06-delivery-check.json`.

| Vista | Escritorio | Móvil |
|---|---|---|
| Inicio/login | [1280](evidencias/hu06-inicio-1280.png) | [390](evidencias/hu06-inicio-390.png) |
| Bandeja | [1280](evidencias/hu06-bandeja-1280.png) | [390](evidencias/hu06-bandeja-390.png) |
| Nuevo análisis | [1280](evidencias/hu06-nuevo-analisis-1280.png) | [390](evidencias/hu06-nuevo-analisis-390.png) |
| Procesamiento | [1280](evidencias/hu06-procesamiento-1280.png) | [390](evidencias/hu06-procesamiento-390.png) |
| Resultado | [1280](evidencias/hu06-resultado-1280.png) | [390](evidencias/hu06-resultado-390.png) |
| Historial | [1280](evidencias/hu06-historial-1280.png) | [390](evidencias/hu06-historial-390.png) |
| Supervisión | [1280](evidencias/hu06-supervision-1280.png) | [390](evidencias/hu06-supervision-390.png) |
| Administración | [1280](evidencias/hu06-administracion-1280.png) | [390](evidencias/hu06-administracion-390.png) |

Las capturas de Administración proceden del esquema E2E aislado; sus UUID/correos de fixture no se presentan como datos de negocio. No contienen contraseñas ni cookies. El desplazamiento horizontal interno hace que una captura estática de móvil muestre solo parte de una tabla: las pruebas desplazan la tabla y acceden al resto de columnas/acciones, sin desbordar la página.

## Problemas detectados y resueltos

1. Los estilos de HU-03 ocultaban todos los span del encabezado móvil. Se corrigió la especificidad para mantener título y rol visibles, sin ocultar logout.
2. Los estilos globales del diagnóstico podían afectar fuentes, tamaño de encabezados y foco del main. El sistema visual se acotó a `.auth-layout` y sus componentes; el diagnóstico existente se conserva.
3. La primera versión de confirmación no cerraba el ciclo Shift+Tab de forma determinista y capturaba tarde el botón de origen, después de deshabilitarlo. Se añadió recorrido de foco compartido y se captura el origen antes del commit. Las 24 pruebas finales pasan.
4. Las lecturas duplicadas de jerarquía en montaje/refresco podían reiniciar una selección. Se cancelan lecturas desmontadas, se monta jerarquía tras cargar Administración y se evita el refresco doble al guardar; se usa la respuesta confirmada y luego el refresco de candidatos.
5. Correos largos y UUID necesitaban ajuste de línea; se conserva la tabla completa con scroll interno y los controles de 44 px.
6. Los tests unitarios iniciales usaban una opción de Playwright (`exact`) que no pertenece a Testing Library; se corrigió el tipado. El build final no tiene errores.

Se repitieron las pruebas tras las correcciones; los reportes finales no corresponden a las ejecuciones iniciales fallidas.

## Conservación del entorno y credenciales

Las cuatro cuentas, contraseñas, roles y relaciones existentes se conservaron. No se ejecutaron preparadores ni resets de usuarios en esta entrega. Los cuatro logins siguen verificados por HTTP y Chromium con logout/revocación. El archivo privado conserva acceso restringido y exclusión de Git:

`C:\Users\PC\Desktop\TESIS APLICACION\docs\local\ACCESOS_DEMO_LOCAL.txt`

`verify-hu06-preservation.py` compara firmas privadas de todas las tablas de negocio y del archivo completo de credenciales antes/después de las comprobaciones de la interfaz. Excluye `auth_sessions`, porque login/logout crean y revocan sesiones de forma legítima, y la tabla de versión Alembic. No vuelca hashes ni claves a los informes. Resultado: usuarios/relaciones/datos previos y archivo privado intactos.

Si el usuario realiza después un cambio legítimo de roles o relaciones desde la aplicación, esa comparación detectará la diferencia; no debe utilizarse para restablecer datos ni interpretarse como una regresión automática. La firma se conserva en `.local`, excluida de Git. `evidencias/hu06-demo-verification.json` y `hu06-delivery-check.json` registran solo resultados públicos.

## Abrir y demostrar

Frontend, backend y PostgreSQL quedan operativos. Abrir `http://127.0.0.1:5173/ingresar` y consultar el archivo privado sin proyectarlo.

1. Ingresar como Verificador, recorrer las vistas comunes desde la sidebar o Menú y mostrar sus etiquetas pendientes. No solicitar un análisis ni presentar resultados inexistentes.
2. Cambiar a un ancho móvil y abrir/cerrar Menú con teclado/Escape. Mostrar login accesible y controles visibles.
3. Ingresar como Administrador: mostrar usuarios/roles/auditoría y jerarquía reales; desplazarse dentro de las tablas en móvil.
4. Si se cambia un rol o supervisor durante la exposición, seleccionar un usuario compatible, confirmar y recargar. Se mantienen las guardas HU-04/05; no se eliminan vínculos automáticamente.
5. Mostrar una confirmación con Tab/Shift+Tab, cancelarla y observar el retorno de foco. Cerrar sesión y comprobar que una URL protegida pide login.
6. Explicar que la adaptación está preparada, pero E3 de Bandeja/Historial se cerrará cuando existan sus consultas y acciones reales.

Después de un reinicio, PowerShell desde el proyecto:

```powershell
Set-Location 'C:\Users\PC\Desktop\TESIS APLICACION'
docker compose up -d --wait
```

Backend, solo si 18080 está libre:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:create_app --factory --app-dir backend --host 127.0.0.1 --port 18080 --reload
```

Frontend en otra terminal, solo si 5173 está libre:

```powershell
Set-Location 'C:\Users\PC\Desktop\TESIS APLICACION'
.\scripts\frontend.ps1 dev
```

No duplicar procesos. Detener con Ctrl+C; `docker compose stop` conserva los volúmenes. No se requiere Azure ni recrear credenciales.

Reproducir pruebas, con PostgreSQL/Azurite y Chromium local disponibles:

```powershell
.\.venv\Scripts\python.exe -m pytest -c backend/pyproject.toml backend/tests -q --junitxml=docs/evidencias/backend-tests.xml
.\scripts\frontend.ps1 test
.\scripts\frontend.ps1 build
.\scripts\e2e.ps1
.\.venv\Scripts\python.exe scripts/run-auth-e2e.py
.\.venv\Scripts\python.exe scripts/run-auth-e2e.py --admin
.\.venv\Scripts\python.exe scripts/run-auth-e2e.py --supervision
.\.venv\Scripts\python.exe scripts/run-auth-e2e.py --responsive
.\.venv\Scripts\python.exe scripts/verify-demo-accounts.py
.\.venv\Scripts\python.exe scripts/verify-foundation.py
.\.venv\Scripts\python.exe scripts/verify-hu06-delivery.py
```

Los runners se ejecutan secuencialmente porque usan 18081/5174. Las claves de prueba permanecen en memoria, no se graban traces/videos, los XML se sanitizan y se limpian solo procesos/esquemas propios. No se usan mocks como evidencia integral.

## Límites y preparación para HU-07

HU-01..05 siguen funcionando. HU-06 permanece PARCIAL por dependencias funcionales, aunque sus comprobaciones técnicas actuales pasan. La revisión de accesibilidad es básica de semántica, foco, teclado, labels, controles y reflujo; no se afirma una certificación WCAG ni cobertura de lectores de pantalla o todos los navegadores físicos. El zoom nativo y dispositivos físicos no se verificaron; se documenta la equivalencia de reflujo.

Para HU-07, leer íntegramente sus CA/Gherkin y conectar el registro real de texto al espacio Nuevo análisis, reutilizando layout, campos y estados accesibles; definir validación/backend/persistencia y permisos antes de habilitar el botón. No activar solicitud PLN, scores o decisiones editoriales hasta sus HU. Integrar progresivamente enlaces, archivos, contexto, procesamiento y resultado mediante sus contratos autorizados, conservando la matriz responsive y las regresiones de roles/jerarquía. No se implementó HU-07 ni ninguna de esas operaciones.

El repositorio permanece local. El commit de esta entrega identifica HU-06 como parcial, sin publicación ni secretos.


**Actualización HU-08:** Enlace ya funciona con recuperación HTTP/HTTPS segura, revisión explícita y alternativa manual, persistencia y consulta privada. Los recorridos nuevos cubren 360/390/768/1280/1440 px. CA02 de HU-06 se amplía a esta modalidad; HU-06 continúa **PARCIAL** por Bandeja/Historial y acciones futuras. Véase [ENTREGA_HU08.md](ENTREGA_HU08.md).


**Actualización HU-09:** PDF/DOCX/JPG/PNG, extracción real/OCR Windows, carga Azurite, confirmación, detalle y descarga autenticada verificados en 360/390/768/1280/1440 px. CA02 de HU-06 se amplía a estos formularios; HU-06 sigue **PARCIAL** por Bandeja/Historial y acciones futuras. HU-09 es **PARCIAL** por el almacenamiento Azure cloud no verificado. Véase [ENTREGA_HU09.md](ENTREGA_HU09.md).


**Actualización HU-10:** los tres formularios incorporan Origen, Autor, Canal y Motivo opcionales, persistidos y consultables/recargables en el detalle. Las acciones reales se verificaron en cinco anchos y con teclado. HU-06 sigue **PARCIAL** por Bandeja/Historial y vistas posteriores; HU-09 sigue **PARCIAL** por Azure cloud. Véase [ENTREGA_HU10.md](ENTREGA_HU10.md).


**Actualización HU-11:** CA02 incorpora código formal y fecha de creación del análisis en confirmación, detalle y procesamiento pendiente, y consulta individual privada por código desde Bandeja. Se verificó en 360/390/768/1280/1440 px. La consulta recupera valores reales y permite abrir el detalle; el listado general, filtros, asignaciones e Historial siguen pendientes. No se cierra E3 completo ni se declara completa HU-06. HU-06 y HU-09 conservan estado **PARCIAL**. Véase [ENTREGA_HU11.md](ENTREGA_HU11.md).

| Alcance responsive tras HU-11 | Estado |
|---|---|
| Identidad y fecha en confirmación/detalle/procesamiento pendiente | Verificado, cinco anchos |
| Consulta de código propio desde Bandeja y apertura de detalle | Verificado, cinco anchos |
| Bandeja con listado, filtros, asignaciones e Historial funcional | Pendiente; HU-06 PARCIAL |


**Actualización HU-12:** Procesamiento para un caso propio incorpora solicitud explícita, estado técnico persistido, respuesta restringida no normalizada, fallos y recarga, verificados en 360/390/768/1280/1440 px con proveedor HTTP de prueba controlado. La integración cloud de HU-12 no fue verificada. HU-06 sigue **PARCIAL** por Bandeja/Historial y acciones futuras; HU-09 sigue **PARCIAL** por Azure Blob cloud. El resultado editorial normalizado pertenece a HU-13. Véase [ENTREGA_HU12.md](ENTREGA_HU12.md).

| Matriz responsive tras HU-12 | Estado |
|---|---|
| Procesamiento técnico de un caso seleccionado, solicitud y fallos | Verificado en cinco anchos; proveedor externo controlado |
| Identidad/fecha, recarga y salida técnica rotulada no validada | Verificado; no acredita inferencia cloud |
| Bandeja general, Historial y resultado editorial/seguimiento avanzado | Pendiente; HU-06 PARCIAL |


**Actualización HU-13:** Procesamiento distingue validación VALID/INVALID/ERROR y permite validar raw histórico sin inferencia adicional; Resultado ofrece una consulta técnica estructurada privada, con niveles traducidos y datos persistidos, recarga y texto HTML inerte. Se verifican cinco anchos (360/390/768/1280/1440). La presentación funcional de prioridad/score HU-14/15, Bandeja general e Historial siguen pendientes. HU-06 permanece **PARCIAL**, al igual que HU-09 y HU-12 por sus dependencias cloud. Véase [ENTREGA_HU13.md](ENTREGA_HU13.md).

| Ampliación responsive HU-13 | Estado |
|---|---|
| Normalización válida/inválida, validación local y vista técnica de resultado | Verificado en cinco anchos con proveedor controlado |
| Identidad, recarga, datos estructurados y texto no confiable inerte | Verificado con FastAPI/PostgreSQL reales |
| Bandeja/Historial y presentación formal HU-14/HU-15 | Pendiente; HU-06 continúa PARCIAL |
