# Entrega HU-04 — Administración de usuarios y roles

Verificación local realizada el 3 de noviembre de 2026 (America/Bogota; evidencia UTC del 4 de noviembre). Alcance: HU-01 a HU-04. HU-05 no implementada. No hay despliegue productivo ni dependencia de Azure.

## Resultado

Administración funcional en `http://127.0.0.1:5173/administracion`: lista usuarios reales de PostgreSQL, muestra UUID/correo/rol/estado, permite confirmar y guardar un rol permitido y consultar su historial. FastAPI aplica la autorización. Los permisos cambian en la siguiente solicitud de una sesión existente. Cada cambio efectivo se confirma junto con su auditoría; un fallo de auditoría revierte el rol.

Las tres cuentas demo están activas, con sus roles originales y claves aleatorias generadas y verificadas. Se probaron login, rutas permitidas/denegadas y logout en los servicios principales, tanto por HTTP como en Chromium. Sus credenciales se consultan exclusivamente en:

`C:\Users\PC\Desktop\TESIS APLICACION\docs\local\ACCESOS_DEMO_LOCAL.txt`

Ese archivo no forma parte de Git ni de este informe. DACL protegida, sin herencia, con una única entrada de acceso para el usuario Windows local. No se imprimieron claves ni cookies.

## Revisión inicial y conservación

Se verificaron los commits `8121fa3` (HU-01/02) y `de0320a` (HU-03) y el árbol limpio inicial. Antes de cambiar el código se repitió la base de 55 pruebas: 38 backend, 7 frontend, 2 E2E de fundamentos y 8 E2E de autenticación; todas aprobaron, junto con build y `alembic check`.

Se leyó íntegramente HU-04, incluidos sus cinco criterios y tres escenarios, en `Contexto/HU_TP1_30_Historias_Usuario.docx`; se revisaron arquitectura, User, AuthSession, AuditLog y el prototipo de Administración (usuarios, roles, estado). Se reutilizan el shell y la navegación HU-03. No se agregan asignaciones de supervisor, métricas ficticias ni controles de historias posteriores. La verificación SHA-256 de los 18 documentos fuente confirma `Contexto` intacto.

## Tecnologías

Se conservan Python 3.12.4, FastAPI 0.162.0, SQLAlchemy 2.1.8, Alembic 1.20.1, psycopg 3.3.7, argon2-cffi 25.1.0; React 19.3.1, Vite 8.3.5, TypeScript 5.9.3, React Router 7.18.5, Node portable 24.22.1 y Playwright 1.56.1. PostgreSQL 17.11 y Azurite 3.37.0 se ejecutan mediante Docker Compose. Las versiones completas ejecutadas constan en `evidencias/verificacion-servicios.json`. No se añadieron dependencias de aplicación ni herramientas globales.

## Archivos y responsabilidades

Rutas relativas a `C:\Users\PC\Desktop\TESIS APLICACION`:

| Archivo creado/modificado | Responsabilidad |
|---|---|
| `backend/app/admin/__init__.py` | Paquete modular HU-04 |
| `backend/app/admin/router.py` | DTO de roles, autorización y tres operaciones administrativas |
| `backend/app/admin/service.py` | Cambio de rol, bloqueo concurrente, guardas e inserción atómica de auditoría |
| `backend/app/auth/roles.py` | Catálogo de roles y destinos compartido |
| `backend/app/auth/router.py` | Reutiliza el catálogo; conserva autenticación existente |
| `backend/app/main.py` | Registra router y habilita PATCH en CORS |
| `backend/app/models.py` | Actualiza descripción; no cambia estructura física |
| `backend/app/demo_credentials.py` | Aprovisionamiento idempotente automático y archivo privado |
| `scripts/protect-demo-directory.ps1` | DACL de directorio/archivo privado; sin configurar Windows globalmente |
| `.gitignore` | Excluye `docs/local/` además de entornos y secretos existentes |
| `frontend/src/Administration.tsx` | Listado, selección/confirmación, mensajes e historial real |
| `frontend/src/administration.css` | Diseño de Administración y tablas con desplazamiento interno |
| `frontend/src/auth.tsx` | Navegación y protección existentes; monta módulo solo en área ADMIN y revalida tras guardar |
| `frontend/src/auth-api.ts` | Mensaje seguro de conflicto HTTP 409 |
| `backend/tests/test_admin.py` | 22 casos contra PostgreSQL, incluidos aprovisionamiento y concurrencia |
| `backend/tests/test_foundation.py` | Actualiza límite de alcance: permite HU-04 y sigue excluyendo registro y HU-05 |
| `frontend/tests/Administration.test.tsx` | Cinco pruebas de interacción y errores con dobles HTTP explícitos |
| `tests/e2e/admin.spec.ts` | Tres recorridos reales, ejecutados en escritorio y móvil |
| `tests/playwright.admin.config.ts` | Configuración de seis E2E HU-04 sin grabar credenciales |
| `scripts/run-auth-e2e.py` | Amplía runner aislado con `--admin` |
| `scripts/verify-demo-accounts.py` | Comprueba demos en PostgreSQL y backend principal; verifica exclusión Git/ACL |
| `scripts/verify-demo-browser.mjs` | Login y logout con las tres cuentas en Chromium principal, captura segura |
| `scripts/verify-hu04-delivery.py` | Consolida los 88 resultados y revisa secretos en archivos rastreados/no ignorados antes del commit |
| `scripts/verify-foundation.py` | Evidencia de servicios y fuentes, alcance HU-01 a HU-04 |
| `README.md`, este informe y `docs/evidencias/*` | Ejecución, decisiones y resultados verificables |

## Endpoints y autorización

| Operación | Acceso | Resultado |
|---|---|---|
| `GET /api/v1/users` | ADMIN autenticado | Usuarios ordenados por correo y UUID; id, email, role, role_label, is_active, is_demo |
| `PATCH /api/v1/users/{user_id}/role` | ADMIN autenticado y Origin permitido | JSON `role` y opcional `expected_role`; devuelve usuario actualizado y `changed` |
| `GET /api/v1/users/role-history` | ADMIN autenticado | Últimos 100 cambios como máximo; filtros opcionales `user_id` y `limit` (1–100) |

Sin sesión: 401. Verificador/Supervisor: 403. UUID inexistente: 404. Rol/cuerpo inválido: 422. Conflicto, último administrador o relación incompatible: 409. Fallo al guardar transacción: 503 seguro. No hay POST de creación pública, DELETE, modificación de contraseñas, perfiles ni jerarquías.

Se mantienen cookies HttpOnly/SameSite y sesiones opacas revocables: PostgreSQL contiene el digest SHA-256 de la sesión y Argon2id de la contraseña. No hay JWT ni almacenamiento de tokens en localStorage. `current_user` obtiene el rol vigente en cada petición. Antes de modificar un rol se vuelve a validar al actor bajo bloqueo, para cubrir cambios concurrentes de sus permisos. Las respuestas privadas usan `no-store` y las mutaciones exigen Origin permitido.

## Transacciones, seguridad y decisiones

Se reutilizan `users` y `audit_logs`: **no se requiere una migración nueva**. `upgrade head` se ejecutó contra PostgreSQL real; revisión `0002_auth_sessions`. `alembic check` devuelve `No new upgrade operations detected`. Cada esquema efímero de integración/E2E también se migra desde cero. No se eliminan tablas ni datos de aplicación.

La escritura toma `LOCK TABLE users IN SHARE ROW EXCLUSIVE MODE`: serializa las modificaciones de roles entre procesos, permite SELECT ordinarios y hace estable el conteo de administradores activos. La prueba concurrente deja exactamente un administrador y rechaza la segunda degradación. Es una solución sencilla para la escala inicial; con mucho volumen, revisar bloqueo más granular. Véase [PostgreSQL 17: bloqueos explícitos](https://www.postgresql.org/docs/17/explicit-locking.html).

Reglas complementarias, distintas de los CA literales:

- Se impide degradar al último administrador activo, aunque existan administradores inactivos.
- `expected_role` detecta una edición obsoleta con 409. Enviar otra vez el mismo rol es un no-op sin evento duplicado.
- Se rechazan cambios incompatibles con vínculos de supervisión preexistentes; no se crean ni reasignan vínculos de HU-05.
- La confirmación y una guarda de envío en React impiden pulsaciones duplicadas durante el guardado.

No hay discrepancias con HU-04 original; el prompt añade estas precisiones de seguridad y operación. La UI muestra solo campos permitidos y nunca hashes; la auditoría registra UUID del actor y afectado, rol anterior/nuevo y fecha UTC, presentada en hora de Perú. No es el módulo completo HU-28.

## Matriz de aceptación original

| Criterio literal | Implementación y evidencia | Estado |
|---|---|---|
| CA01: El módulo de administración presenta la lista de usuarios y su rol actual. | GET real, tabla con UUID/correo/rol/estado; `test_real_list_has_current_roles_states_and_safe_identifiers`; E2E E1 en dos tamaños | Cumplido |
| CA02: El administrador puede asignar uno de los tres roles definidos y guardar el cambio. | PATCH validado, COMMIT y nueva lectura; `test_allowed_role_persists_and_is_audited_atomically` parametrizado en los tres roles; E2E guardar/recargar | Cumplido |
| CA03: El backend comprueba el rol de quien solicita modificar permisos, no solo la interfaz. | `require_admin` y revalidación transaccional del actor; pruebas anónimo/VERIFIER/SUPERVISOR; API directa E2E | Cumplido |
| CA04: Los cambios realizados quedan registrados para consulta de auditoría. | AuditLog atómico y GET protegido; verifica actor/afectado/roles/hora; prueba de fallo real de restricción que revierte rol y evento | Cumplido |
| CA05: Los usuarios sin privilegios administrativos no pueden modificar roles. | 401/403 backend, ruta UI protegida, sin módulo para otros roles; pruebas E2 y sesiones con permisos actualizados | Cumplido |

No quedan criterios originales pendientes.

## Escenarios Gherkin originales y resultados

| Escenario y texto | Comprobación ejecutada | Resultado |
|---|---|---|
| E1 — Cambio de rol autorizado: DADO he ingresado como administrador y existe un usuario registrado; CUANDO selecciono un rol permitido y guardo; ENTONCES el usuario muestra su nuevo rol y se aplican sus permisos. | Backend: tres roles, recuperación desde otra sesión SQLAlchemy, misma cookie con acceso nuevo y rechazo del antiguo. Chromium: selector, cancelar, confirmar, recarga, historial y restauración | Aprobado |
| E2 — Intento sin permiso: DADO he iniciado sesión como verificador; CUANDO intento acceder a la operación de cambio de roles; ENTONCES la solicitud se rechaza por falta de autorización. | HTTP directo rechaza GET/PATCH/historial con 403 sin cambiar usuario/auditoría. Repetido con Supervisor y con URL directa en navegador | Aprobado |
| E3 — Rol no reconocido: DADO he ingresado como administrador; CUANDO envío un rol distinto de los tres permitidos; ENTONCES el backend rechaza el cambio sin alterar el rol existente. | ROOT, minúsculas, campo ausente y campo adicional rechazados con 422; rol conservado y cero eventos; también E2E API real | Aprobado |

## Pruebas finales ejecutadas

| Suite | Pruebas | Fallos | Evidencia |
|---|---:|---:|---|
| Backend completo HU-01 a HU-04 | 60 (38 existentes + 22 HU-04) | 0 | `evidencias/backend-tests.xml` |
| Frontend Vitest | 12 (7 existentes + 5 HU-04) | 0 | `evidencias/frontend-tests.xml` |
| Chromium fundamentos, escritorio/móvil | 2 | 0 | `evidencias/e2e-tests.xml` |
| Chromium autenticación HU-03, escritorio/móvil | 8 | 0 | `evidencias/hu03-e2e-tests.xml` |
| Chromium administración HU-04, escritorio/móvil | 6 | 0 | `evidencias/hu04-e2e-tests.xml` |
| **Total automatizado** | **88** | **0** | Sin skips |

Comprobación adicional de las tres cuentas de aplicación: `evidencias/hu04-demo-verification.json` incluye login HTTP/navegador, rol esperado, rutas, rechazo de otros roles y logout/replay, sin secretos. No se suma como otra suite pytest/Playwright al total de 88. El preparador se ejecutó nuevamente y reportó las tres cuentas conservadas.

Otros checks aprobados: `tsc -b && vite build`, Ruff, `compileall`, Alembic upgrade/check, SELECT real, salud HTTP 200, frontend HTTP 200, nueve tablas, tres cuentas demo activas con Argon2id, hashes de los 18 archivos Contexto, exclusión Git y ACL. Se comprobó el protector de DACL tanto con PowerShell 7 como con Windows PowerShell 5. No hay errores de compilación. Advertencia de dependencia: Starlette anuncia futura sustitución del adaptador HTTPX de TestClient; los tests pasan. Node muestra aviso de variables de color, sin afectar pruebas.

Los tests de backend usan esquemas PostgreSQL efímeros propios; el fallo de auditoría se fuerza con una restricción real solo dentro de su esquema de prueba. Los E2E usan servidores y esquemas propios, sin interceptar respuestas. Solo los tests unitarios React usan dobles HTTP para estados, cancelación, errores y prevención de duplicados; no se presentan como evidencia de persistencia. Se revisaron las capturas escritorio/móvil; no hay desbordamiento horizontal de página. Los dos fallos iniciales E2E se debían a una espera incompleta de la prueba al restaurar el rol: se corrigió para esperar el PATCH confirmado y la ejecución final pasa.

## Capturas

- `evidencias/hu04-admin-1280.png`: cambio y auditoría en datos de prueba del esquema E2E.
- `evidencias/hu04-admin-390.png`: tabla e historial con desplazamiento interno en móvil.
- `evidencias/hu04-demo-admin-local.png`: módulo abierto con la cuenta demo real del entorno principal, roles originales.

La base principal puede mostrar historial vacío inicialmente: las modificaciones de prueba se realizan en esquemas aislados. No se inventan eventos para poblarla.

## Inicio y parada en Windows

Las cuentas están listas. Si los servicios siguen encendidos, abrir `http://127.0.0.1:5173/ingresar` y consultar el archivo privado indicado arriba. Para reiniciar desde PowerShell:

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

No iniciar otro proceso si el puerto ya está ocupado por estos servidores. Usar `127.0.0.1` en ambas URLs. Detener con Ctrl+C en sus terminales; `docker compose stop` conserva los volúmenes. No usar eliminación de volúmenes para parar.

Reproducir pruebas (PostgreSQL/Azurite encendidos; Chromium local ya instalado):

```powershell
.\.venv\Scripts\python.exe -m pytest -c .\backend\pyproject.toml .\backend\tests -q --junitxml=docs/evidencias/backend-tests.xml
.\scripts\frontend.ps1 test
.\scripts\frontend.ps1 build
.\scripts\e2e.ps1
.\.venv\Scripts\python.exe .\scripts\run-auth-e2e.py
.\.venv\Scripts\python.exe .\scripts\run-auth-e2e.py --admin
.\.venv\Scripts\python.exe .\scripts\verify-demo-accounts.py
.\.venv\Scripts\python.exe .\scripts\verify-foundation.py
```

## Demostración ante el profesor

1. Abrir login y consultar localmente el archivo privado sin proyectarlo.
2. Ingresar con demo Administrador. Mostrar tabla de PostgreSQL y los roles originales.
3. Seleccionar Supervisor/Editor para demo Verificador; Guardar y Confirmar cambio.
4. Mostrar mensaje, recargar y comprobar rol; mostrar historial con actor/usuario/antes/después/hora.
5. Restaurar demo Verificador a Verificador y confirmar; mostrar el segundo evento.
6. Cerrar sesión. Ingresar como Verificador; acceder a su área y abrir `/administracion`: debe mostrar acceso no autorizado. Repetir con Supervisor/Editor si se solicita.
7. Cerrar sesión y volver a la ruta protegida: debe pedir login.
8. Como regla complementaria, intentar degradar al único demo Administrador: el sistema rechaza y conserva su rol.

Todas estas acciones usan la UI. Si la demostración dejó cambios en las tres cuentas demo, el preparador automático puede restaurarlas: `.\.venv\Scripts\python.exe -m app.demo_credentials`; luego comprobar con `scripts/verify-demo-accounts.py`. No altera usuarios no-demo. El historial de la operación administrativa se conserva.

## Riesgos, límites y siguiente HU

- Entorno local de desarrollo: HTTP con cookie Secure desactivada. Azure requiere HTTPS, Secure, orígenes concretos, secretos externos y preferentemente frontend/API bajo un mismo sitio. No hay bloqueo técnico para ese despliegue; no se realizó en esta entrega.
- Historial limitado a los últimos 100 cambios y listado sin paginación: suficiente para HU-04 local; revisar paginación y retención con el volumen real. No se implementa HU-28.
- El archivo privado contiene claves legibles porque el usuario lo solicitó para la sustentación. No compartirlo ni sincronizarlo públicamente; no se utiliza en producción. Un administrador del sistema puede tomar posesión de archivos pese a su DACL.
- PostgreSQL y filesystem no comparten una transacción. Se prepara el archivo temporal restringido antes del COMMIT y se reemplaza al confirmar; si falla el reemplazo por disco/antivirus, volver a ejecutar el preparador para reparar coherencia. No se expone una clave por logs como recuperación.
- El bloqueo serializa escrituras de usuarios; revisar granularidad si aumenta la concurrencia. El límite de login sigue siendo por proceso, como en HU-03; antes de exposición pública revisar protección distribuida.
- No se hicieron cambios globales de Windows, instalaciones globales, borrados de datos existentes ni publicación remota. Las únicas rotaciones/restauraciones de aplicación se limitaron a las tres cuentas marcadas demo autorizadas.
- HU-01, HU-02 y HU-03 conservan sus pruebas y funcionan. HU-04 cumple sus cinco criterios y tres escenarios. No quedan CA pendientes.
- Antes de HU-05: leer todos sus CA/Gherkin y el diseño de supervisión; definir invariantes para Verificador→Supervisor, cómo tratar cambios de rol con vínculos existentes y restricciones de visibilidad por equipo. Añadir migraciones solo si hacen falta y pruebas cruzadas de autorización. **Se requiere nueva autorización; HU-05 no se inició.**
