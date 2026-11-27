# Entrega HU-05 — Relación Supervisor–Verificador

Fecha: 4 de noviembre de 2026, America/Bogota. Proyecto local: `C:\Users\PC\Desktop\TESIS APLICACION`. Alcance completado: HU-01 a HU-05. No se implementaron HU-06, HU-07, HU-26 ni historias posteriores.

## Resultado funcional

En `http://127.0.0.1:5173/administracion`, el Administrador dispone de **Supervisores y verificadores**. Puede ver verificadores de PostgreSQL, distinguir «Sin supervisor», consultar la asociación vigente, elegir únicamente candidatos con rol Supervisor/Editor, confirmar y guardar. La asignación y reasignación persisten después de recargar. Se aplican permisos reales en FastAPI, no solo controles visuales.

Se reutiliza `users.supervisor_id`: FK al usuario supervisor, índice y restricción contra autorreferencia ya existentes. No se agrega infraestructura ni otro modelo. El cambio modifica únicamente la relación/fecha de actualización del verificador y registra un evento técnico; no modifica contenido, análisis ni asignaciones de casos.

## Recuperación y verificación inicial

Se comprobó Git limpio y el commit `7079bf9`, junto con `de0320a` y `8121fa3`. Docker Engine 28.1.1 estaba disponible; los contenedores PostgreSQL/Azurite estaban detenidos después del reinicio. `docker compose up -d --wait` recuperó los servicios existentes con sus volúmenes, sin borrarlos. Alembic confirmó `0002_auth_sessions`. No había procesos escuchando en 18080/5173, por lo que se iniciaron backend/frontend con los comandos del README; `/health/ready` y el frontend responden correctamente.

Antes de implementar se repitieron las **88 pruebas anteriores**: 60 backend, 12 frontend y 16 de navegador, todas aprobadas. Se verificaron los tres logins originales por HTTP y Chromium, sus permisos y logout/revocación. Los E2E HU-04 volvieron a probar listado, cambio persistido, auditoría y restricciones. Las contraseñas existentes funcionaban y no se regeneraron.

Se leyó HU-05 completa, criterios y Gherkin, en `Contexto/HU_TP1_30_Historias_Usuario.docx`; se revisaron el modelo lógico, código de Administración y prototipos disponibles. Los cinco criterios del prompt coinciden con el documento original. Se conservaron los 18 archivos fuente de `Contexto`, comprobados mediante SHA-256.

## Cuentas preparadas

| Cuenta de demostración | Rol | Estado |
|---|---|---|
| demo.admin@tp1.invalid | ADMIN | Activa, conservada |
| demo.verificador@tp1.invalid | VERIFIER | Activa, conservada |
| demo.editor@tp1.invalid | SUPERVISOR | Activa, conservada |
| demo.editor2@tp1.invalid | SUPERVISOR | Activa, creada para HU-05 |

El archivo privado existente se amplió con la cuarta cuenta:

`C:\Users\PC\Desktop\TESIS APLICACION\docs\local\ACCESOS_DEMO_LOCAL.txt`

Contiene los accesos para uso local y no forma parte del repositorio ni del informe. Se verificaron `.gitignore`, ausencia en el índice y DACL restringida al usuario local. La nueva clave es criptográfica de 32 caracteres y PostgreSQL almacena solo Argon2id. No se imprimieron claves/tokens ni se capturaron formularios con contraseña.

`python -m app.demo_supervisor` se ejecutó dos veces: primero creó la segunda cuenta y después la conservó. Antes/después se comparó una firma SHA-256 por cuenta original que cubre UUID, rol, estado activo, marca demo, hash Argon2id y contraseña privada. Las tres firmas son idénticas. No se alteraron otras cuentas. Una cuenta no-demo conflictiva provoca aborto, probado en esquema aislado.

`scripts/verify-demo-accounts.py` verificó automáticamente las **cuatro** cuentas con backend/PostgreSQL y Chromium reales: login, destino correcto, rechazo de otros roles, logout y rechazo del replay de la cookie. Evidencia: `evidencias/hu05-demo-verification.json`. El entorno principal se dejó sin cambiar la relación del verificador mediante tests; las asignaciones E2E son exclusivamente de esquemas aislados. El profesor puede comenzar por la primera asignación.

## Endpoints y arquitectura

| Endpoint nuevo | Permiso | Datos |
|---|---|---|
| `GET /api/v1/users/supervision` | ADMIN autenticado | `{verifiers, supervisors}`; cada verificador incluye supervisor_id/email actuales; candidatos filtrados por rol SUPERVISOR |
| `PATCH /api/v1/users/{user_id}/supervisor` | ADMIN autenticado, Origin permitido | `supervisor_id`: UUID requerido; `expected_supervisor_id`: UUID o null, campo requerido |

Ejemplo de primera asignación, con UUID reales obtenidos del GET:

```json
{"supervisor_id":"<UUID del supervisor>","expected_supervisor_id":null}
```

Para reasignar, enviar como `expected_supervisor_id` el UUID vigente observado. La UI lo hace automáticamente. Respuesta 200: `{verifier, changed}`. Repetir la misma relación devuelve `changed:false` sin otro evento.

Sin sesión: 401; Verificador/Supervisor: 403; usuario inexistente: 404; rol incompatible, autoasignación, UUID/cuerpo inválido: 422; edición obsoleta: 409; fallo transaccional: 503 seguro. No se devuelven contraseñas ni hashes.

Se separan endpoints/Pydantic en `router.py`, lógica/validaciones/persistencia en `supervision.py` y autorización/bloqueo compartidos con HU-04 en `service.py`. Se revalida al actor tras tomar el bloqueo para cubrir pérdida concurrente del permiso ADMIN. El listado usa una sola consulta para un snapshot consistente de roles/relaciones. Se mantienen Argon2id, sesiones HttpOnly, revocación, Origin/CORS y no-store existentes.

## Integridad y concurrencia

Se comparte `LOCK TABLE users IN SHARE ROW EXCLUSIVE MODE` con la modificación de roles HU-04. Esto serializa asignaciones y cambios de rol entre procesos. Los SELECT ordinarios siguen permitidos. Dos asignaciones distintas basadas en la misma relación inicial producen una confirmación y un 409; una carrera entre asignación y degradación del supervisor produce una relación válida o un rechazo, nunca una referencia incompatible.

HU-04 sigue rechazando la promoción de un verificador con supervisor y la degradación de un supervisor con verificadores asociados. Una reasignación libera al supervisor anterior si ya no tiene otros verificadores; se probó que entonces sí puede cambiar de rol. No se eliminan relaciones ni análisis automáticamente.

La relación se guarda junto con `USER_SUPERVISOR_CHANGED` en AuditLog, con actor, afectado, supervisor anterior/nuevo y fecha. Si el INSERT del evento falla, PostgreSQL revierte la relación: verificado mediante una restricción real solo en el esquema efímero. El historial HU-04 sigue mostrando exclusivamente cambios de rol; no se añadió un módulo completo de auditoría.

Decisiones sencillas compatibles con el documento:

- Un supervisor debe tener rol SUPERVISOR; no hay roles múltiples. ADMIN y VERIFIER no son candidatos.
- No se excluyen usuarios inactivos por una regla nueva: HU-05 exige el rol, no una condición adicional de activación. La UI identifica candidatos inactivos; las cuatro cuentas demo están activas.
- No se incorpora desasignación a null ni borrado de vínculos, funcionalidades no solicitadas. Null en `expected_supervisor_id` expresa ausencia previa, no una orden de eliminación.
- Se exige la relación previa observada para prevenir sobrescrituras concurrentes; ante 409 se actualiza la jerarquía y se vuelve a confirmar.
- La gestión es entre personas; no distribuye análisis individuales (HU-26) ni implementa visibilidad de casos/equipos de historias posteriores.

## Migraciones y datos

**No fue necesaria una nueva migración.** `users.supervisor_id`, FK, índice y restricción de autorreferencia ya formaban parte del diseño vigente. Se ejecutó `alembic upgrade head` contra PostgreSQL real y `alembic check`: `No new upgrade operations detected`. Sigue vigente `0002_auth_sessions`; cada esquema aislado también se migra desde cero.

No se borró ni restableció la base principal. No se usaron `down -v`, eliminaciones de volúmenes, noticias inventadas ni resultados IA. La única adición de datos principales es el segundo usuario demo autorizado. Los tests crean y eliminan exclusivamente sus esquemas `tp1_test_<uuid>`/`tp1_test_e2e_<uuid>` y recursos propios.

## Matriz de criterios originales

| CA literal | Implementación y evidencia | Estado |
|---|---|---|
| CA01: La administración permite seleccionar un usuario de rol Supervisor/Editor para un verificador. | GET filtrado y selector real de candidatos; tests UI y E2E desktop/móvil | Cumplido |
| CA02: El sistema almacena la asociación y permite consultar al supervisor vigente del verificador. | PATCH + COMMIT, lectura por conexión nueva, GET y recarga real del navegador | Cumplido |
| CA03: No se permite asignar como supervisor a un usuario que no tenga ese rol. | Validación backend; ADMIN/VERIFIER/autoasignación rechazados 422 sin cambios; UI ofrece solo candidatos válidos | Cumplido |
| CA04: Una reasignación de supervisor actualiza la relación sin eliminar análisis previos del verificador. | Reasignación real; snapshot de TODAS las columnas de Analysis, Content, RiskIndicator y AnalysisAssignment antes/después idéntico; conexión nueva recupera nueva relación | Cumplido |
| CA05: La modificación de la relación es exclusiva del administrador. | require_admin + revalidación bajo bloqueo; 401 anónimo, 403 otros roles, acceso directo API/URL denegado | Cumplido |

No hay criterios pendientes. CA04 se demuestra por **integridad en PostgreSQL**, con fixtures controladas en esquemas aislados: todavía no existe pantalla de casos de HU-07. El test no presenta esos registros como análisis periodísticos reales ni expone una funcionalidad de creación de casos.

## Escenarios Gherkin originales

| Escenario | DADO / CUANDO / ENTONCES originales | Evidencia |
|---|---|---|
| E1 — Asignación válida | existen un supervisor y un verificador registrados / selecciono al supervisor y guardo la relación / el verificador queda asociado al supervisor seleccionado | `test_assignment_query_and_new_connection_persistence`; Chromium selecciona, confirma, consulta y recarga |
| E2 — Rol incompatible | el usuario seleccionado no tiene rol Supervisor/Editor / intento registrarlo como supervisor / el sistema no permite guardar esa asociación | `test_wrong_supervisor_role_and_self_assignment_rejected`; E2E envía ADMIN y VERIFIER, comprueba 422 y relación conservada |
| E3 — Cambio de supervisor | un verificador ya tiene supervisor / selecciono otro supervisor válido y guardo / se actualiza la relación y permanecen los análisis existentes | `test_reassignment_preserves_all_previous_analysis_and_related_data`; E2E cambia entre dos supervisores y recarga |

Los tres escenarios usan FastAPI y PostgreSQL reales. No se usan mocks para acreditar su cumplimiento integral.

## Resultados de pruebas

| Suite final | Aprobadas | Fallos/skips | Evidencia |
|---|---:|---:|---|
| Backend completo HU-01..05 | 81 (60 anteriores + 21 HU-05) | 0 | `evidencias/backend-tests.xml` |
| React/Vitest | 18 (12 anteriores + 6 HU-05) | 0 | `evidencias/frontend-tests.xml` |
| Chromium fundamentos desktop/móvil | 2 | 0 | `evidencias/e2e-tests.xml` |
| Chromium HU-03 desktop/móvil | 8 | 0 | `evidencias/hu03-e2e-tests.xml` |
| Chromium HU-04 desktop/móvil | 6 | 0 | `evidencias/hu04-e2e-tests.xml` |
| Chromium HU-05 desktop/móvil | 6 | 0 | `evidencias/hu05-e2e-tests.xml` |
| **Total** | **121** | **0** | 33 pruebas más que HU-04 |

`evidencias/hu05-backend-tests.xml` contiene los 21 casos extraídos de la misma ejecución completa, sin contarlos dos veces. Se ejecutaron además build TypeScript/Vite, compileall, Ruff, Alembic, salud real y verificación de secretos. `evidencias/hu05-delivery-check.json` consolida los conteos y la revisión Git. La comprobación HTTP/Chromium de las cuatro cuentas principales se reporta aparte y no infla el total de 121.

Los tests backend/E2E usan PostgreSQL y servidores reales; los tests unitarios React identifican sus dobles HTTP para interacciones/estados (sin afirmar persistencia). Se probaron inexistentes, campos obligatorios, usuarios no verificadores, roles incompatibles, inactividad sin restricciones arbitrarias, duplicados, conflictos, concurrencia con HU-04, fallo real de auditoría y conservación/idempotencia de cuentas.

## Archivos creados o modificados

| Ruta relativa al proyecto | Responsabilidad |
|---|---|
| `backend/app/admin/supervision.py` (nuevo) | Consulta, validación y asignación transaccional HU-05 |
| `backend/app/admin/router.py` | Dos endpoints y DTO UUID/relación previa |
| `backend/app/admin/service.py` | Reutiliza validación de administrador bajo bloqueo; conserva guardas HU-04 |
| `backend/app/demo_supervisor.py` (nuevo) | Segundo supervisor demo y firma de conservación de originales |
| `backend/app/demo_credentials.py` | Conserva entradas privadas adicionales al preparar las tres cuentas originales |
| `backend/tests/test_supervision.py` (nuevo) | 21 pruebas PostgreSQL, integridad, concurrencia y demos |
| `frontend/src/Supervision.tsx` (nuevo) | Tabla, candidatos, confirmación y estados de jerarquía |
| `frontend/src/Administration.tsx` | Integra sección y refresca candidatos tras cambios de roles |
| `frontend/src/administration.css` | Estilos coherentes y tabla/selector responsive |
| `frontend/tests/Supervision.test.tsx` (nuevo) | Seis pruebas UI con dobles explícitos |
| `frontend/tests/Administration.test.tsx` | Adapta mock al nuevo GET y admite alertas de los dos paneles al perder acceso |
| `tests/e2e/supervision.spec.ts`, `tests/playwright.supervision.config.ts` (nuevos) | Seis recorridos reales desktop/móvil |
| `scripts/run-auth-e2e.py` | Opción --supervision, segundo supervisor solo en esquema de prueba |
| `scripts/verify-demo-accounts.py`, `scripts/verify-demo-browser.mjs` | Cuatro cuentas, firma original y captura segura del módulo principal |
| `scripts/verify-foundation.py` | Estado HU-01..05 y cuatro cuentas, fuentes intactas |
| `scripts/verify-hu05-delivery.py` (nuevo) | Conteos, revisión de secretos y evidencia consolidada |
| `README.md`, `docs/ENTREGA_HU05.md`, `docs/evidencias/*` | Instrucciones y resultados reales actualizados |

No se modificaron documentos de Contexto, modelos físicos, dependencias ni herramientas globales. Se conservan las versiones de la entrega HU-04: React 19.3.1, Vite 8.3.5, TS 5.9.3, Python 3.12.4, FastAPI 0.162.0, SQLAlchemy 2.1.8, PostgreSQL 17.11, Playwright 1.56.1. Inventario exacto: `evidencias/verificacion-servicios.json`.

## Capturas revisadas

- `evidencias/hu05-supervision-1280.png`: Administración con segundo supervisor asignado, datos E2E aislados.
- `evidencias/hu05-supervision-390.png`: móvil con tabla de desplazamiento horizontal interno, sin desbordar la página.
- `evidencias/hu05-demo-admin-local.png`: cuentas reales del entorno local listas para la primera asignación.

No contienen contraseñas, hashes ni cookies. Se revisaron las imágenes y la comprobación de anchura en navegador.

## Abrir, iniciar y detener

Los servicios quedaron operativos. Abrir `http://127.0.0.1:5173/ingresar`, consultar el archivo privado sin proyectarlo e ingresar como Administrador. Si ya están activos, no iniciar procesos duplicados.

Para recuperar el entorno después de otro reinicio, PowerShell:

```powershell
Set-Location 'C:\Users\PC\Desktop\TESIS APLICACION'
docker compose up -d --wait
.\.venv\Scripts\python.exe -m alembic -c .\backend\alembic.ini upgrade head
```

Terminal backend:

```powershell
Set-Location 'C:\Users\PC\Desktop\TESIS APLICACION'
.\.venv\Scripts\python.exe -m uvicorn app.main:create_app --factory --app-dir backend --host 127.0.0.1 --port 18080 --reload
```

Terminal frontend:

```powershell
Set-Location 'C:\Users\PC\Desktop\TESIS APLICACION'
.\scripts\frontend.ps1 dev
```

Consultar `http://127.0.0.1:18080/health/ready`. Usar 127.0.0.1 en ambas URLs. Detener frontend/backend con Ctrl+C; `docker compose stop` conserva los volúmenes. Las cuentas ya están preparadas: no es necesario ejecutar un reset.

Reproducir las pruebas con PostgreSQL/Azurite encendidos y Chromium local instalado:

```powershell
.\.venv\Scripts\python.exe -m pytest -c backend/pyproject.toml backend/tests -q --junitxml=docs/evidencias/backend-tests.xml
.\scripts\frontend.ps1 test
.\scripts\frontend.ps1 build
.\scripts\e2e.ps1
.\.venv\Scripts\python.exe scripts/run-auth-e2e.py
.\.venv\Scripts\python.exe scripts/run-auth-e2e.py --admin
.\.venv\Scripts\python.exe scripts/run-auth-e2e.py --supervision
.\.venv\Scripts\python.exe scripts/verify-demo-accounts.py
.\.venv\Scripts\python.exe scripts/verify-foundation.py
.\.venv\Scripts\python.exe scripts/verify-hu05-delivery.py
```

Ejecutar los runners E2E secuencialmente porque usan 18081/5174. Sus procesos/esquemas son propios y se limpian al terminar; no tocan los usuarios de la aplicación.

## Procedimiento ante el profesor

1. Abrir login y consultar las claves en el archivo privado sin mostrarlo en la proyección.
2. Ingresar como demo Administrador y abrir Administración.
3. Mostrar las cuatro cuentas y, más abajo, Supervisores y verificadores. Identificar al demo Verificador y sus candidatos.
4. Elegir `demo.editor@tp1.invalid`, pulsar Guardar supervisor y Confirmar asignación.
5. Mostrar éxito y recargar: el supervisor vigente permanece.
6. Elegir `demo.editor2@tp1.invalid`, guardar/confirmar y recargar. Mostrar la relación actualizada.
7. Para demostrar rechazo de rol incorrecto, ejecutar la comprobación técnica reproducible (la UI no ofrece candidatos inválidos):

```powershell
.\.venv\Scripts\python.exe -m pytest -c backend/pyproject.toml backend/tests/test_supervision.py -q -k wrong_supervisor_role
```

8. Para acreditar CA04 sin una pantalla de casos todavía inexistente:

```powershell
.\.venv\Scripts\python.exe -m pytest -c backend/pyproject.toml backend/tests/test_supervision.py -q -k reassignment_preserves
```

9. Explicar que ambas comprobaciones usan PostgreSQL real en esquemas aislados; no requieren editar SQL ni datos principales.
10. Cerrar sesión, ingresar como demo Verificador y abrir `/administracion`: Acceso no autorizado, sin acceso al módulo. El intento directo de PATCH con su sesión también está probado con 403. Repetir con Supervisor si se solicita.

Después de la exposición se puede volver al primer supervisor mediante la misma interfaz, sin reset de usuarios ni contraseñas.

## Problemas resueltos y limitaciones

- Servicios detenidos tras reinicio: recuperados con Compose y servidores locales, sin pérdida de volúmenes ni procesos duplicados.
- El test UI HU-04 asumía una sola alerta global; al añadir el segundo panel, un 403 produce avisos en ambos. Se ajustó el test a comprobar todos los avisos y la ausencia de controles, conservando la protección.
- El preparador HU-04 reconstruía solo tres entradas privadas: se corrigió para conservar la cuarta. La prueba de compatibilidad verifica que no se pierde su acceso.
- Fixture PostgreSQL compartida: se reutiliza el módulo de HU-04 sin duplicar lógica de creación/limpieza de esquemas; Ruff y suite completa pasan.
- Advertencias existentes sin fallos: Starlette anuncia deprecación futura del adaptador HTTPX TestClient; Node avisa sobre variables de color. No hay errores de compilación.
- El bloqueo de tabla prioriza sencillez e integridad a escala inicial. Revisar granularidad ante alta concurrencia; no se añadieron microservicios.
- El listado no está paginado. El archivo privado contiene claves legibles por petición del usuario, protegido para uso local; no publicarlo. Administradores del sistema pueden tomar posesión de archivos pese a la DACL.
- PostgreSQL y filesystem no comparten transacción. El temporal privado se prepara antes del COMMIT y se reemplaza después. Si falla el disco/reemplazo o falta la clave privada de una segunda cuenta ya existente, el preparador aborta sin rotar contraseñas: recuperar el archivo privado o autorizar expresamente una recuperación de esa cuenta. No se expone una clave por logs.
- No existe interfaz para desasignar jerarquías, crear análisis ni repartir casos; no son parte de HU-05. Se conserva la compatibilidad futura con Azure (HTTPS/Secure, orígenes concretos y secretos externos), sin desplegar a producción.

## Estado y siguiente historia

HU-01, HU-02, HU-03 y HU-04: funcionando y con regresión completa aprobada. HU-05: cinco criterios y tres escenarios cumplidos. Sin criterios pendientes.

HU-06 se titula «Interfaz web adaptable». Antes de implementarla, leer íntegramente sus criterios/Gherkin y prototipos y acordar cómo verificar las vistas previstas que todavía no tienen funcionalidad autorizada. Revisar controles de Administración en móvil, desplazamiento de tablas, foco/teclado, tamaños táctiles y orientación; ampliar la matriz Playwright de resoluciones conservando la regresión de permisos/persistencia. No simular pantallas de análisis/casos para afirmar funciones posteriores. **HU-06 no se inició; requiere nueva autorización.** El repositorio se mantiene local, sin publicación en GitHub.
