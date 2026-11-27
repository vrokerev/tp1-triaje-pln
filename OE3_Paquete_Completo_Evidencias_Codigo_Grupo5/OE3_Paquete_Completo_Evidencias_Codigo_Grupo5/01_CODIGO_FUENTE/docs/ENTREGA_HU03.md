# Entrega técnica de HU-03 Inicio de sesión por roles

Fecha: 3 de noviembre de 2026, America/Bogota. Proyecto TP1–ISW. Directorio: C:\Users\PC\Desktop\TESIS APLICACION.

**Resultado: HU-03 implementada y verificada en entorno local, con cinco criterios y tres escenarios cumplidos. HU-01 y HU-02 conservan su funcionamiento.** Se detiene el desarrollo antes de HU-04. No hay administración de usuarios, edición de roles, jerarquías, registro público, análisis o funcionalidades editoriales implementadas por anticipado.

## Verificación previa y Git

Antes de cambiar la aplicación se ejecutaron nuevamente las 21 pruebas de HU-01/HU-02: 15 backend, cuatro frontend y dos E2E reales. También pasaron compilación, comprobación Alembic y conectividad. Se comprobó que no había commits y se registró el commit local **8121fa3**, con el avance verificado, usando la identidad Git ya configurada. Se revisó el índice para excluir secretos, entornos y datos temporales. No se modificó configuración Git global ni se publicó un remoto.

Se releyó HU-03 completa en el DOCX original: cinco CA y tres escenarios. Se revisaron users, sus tres roles y campos de actividad/hash, la arquitectura modular y el montaje de prototipo Inicio de Memoria/Capstone. Se conserva correo/contraseña/Ingresar, tarjeta y navegación lateral oscura; la versión móvil se verificó con navegador real. Los frames Figma reales no están en la carpeta del plugin, por lo que no se afirma validación de un prototipo Figma vivo.

Los informes HU-01/HU-02 son históricos y su versión íntegra permanece en 8121fa3. Esta entrega amplía el esquema y las pruebas, sin invalidar sus criterios originales.

## Archivos creados o modificados

| Archivo o grupo | Responsabilidad |
|---|---|
| backend/app/auth/security.py | Argon2id, verificación y SHA-256 del identificador de sesión |
| backend/app/auth/models.py | Sesión persistida con usuario, digest único, vencimiento y revocación |
| backend/app/auth/router.py | Login, identidad, logout, validación de origen, límites de intentos y acceso por rol |
| backend/app/auth/__init__.py | Módulo independiente de autenticación |
| backend/app/demo_accounts.py | Preparación local idempotente y restablecimiento explícito de cuentas de prueba |
| backend/app/main.py | Integra router, CORS con credenciales, errores de validación sanitizados, no-store y readiness de la revisión 0002 |
| backend/app/core/config.py | Entorno, duración de sesión y atributos de cookie; producción exige Secure |
| backend/app/models.py | Añade marca is_demo sin alterar roles/contraseñas previas |
| backend/migrations/versions/0002_auth_sessions.py | Migración aditiva de sesiones y marca demo; no borra tablas o datos |
| backend/migrations/env.py | Incluye metadata del nuevo módulo |
| backend/pyproject.toml y requirements.lock | Dependencia Argon2 y versiones exactas del entorno |
| backend/tests/test_auth.py | 23 casos nuevos de autenticación, sesión, permisos y preparador demo |
| backend/tests/test_foundation.py y test_persistence.py | Conservan comprobaciones anteriores y admiten nuevos endpoints/revisión autorizados |
| frontend/src/App.tsx | Rutas públicas y protegidas de HU-03 |
| frontend/src/Foundation.tsx | Conserva la pantalla diagnóstica anterior en /estado |
| frontend/src/auth.tsx | Formulario, sesión, destino por rol, permisos consultados al servidor y logout |
| frontend/src/auth-api.ts | Cliente API con cookie, timeout y errores seguros, sin token accesible a JavaScript |
| frontend/src/auth.css | Login y áreas adaptables basados en el prototipo |
| frontend/package.json y lock | React Router y lock actualizado |
| frontend/tests/auth.test.tsx | Tres casos de interacción con dobles HTTP identificados |
| frontend/tests/App.test.tsx | Las tres pruebas diagnósticas anteriores apuntan a Foundation |
| tests/e2e/auth.spec.ts y playwright.auth.config.ts | Ocho recorridos reales desktop/mobile de login, errores, permisos, recarga y logout |
| tests/e2e/foundation.spec.ts y playwright.config.ts | Conservan dos recorridos de fundamentos en /estado, separados de autenticación |
| scripts/run-auth-e2e.py | Esquema PostgreSQL/servidores temporales propios; secretos de prueba solo en memoria y XML sanitizado |
| scripts/verify-foundation.py | Verifica las ocho entidades previas más sesiones, revisión, servicios y hashes de fuentes |
| .env.example y README.md | Configuración, inicio, cuentas, pruebas, demostración y futura publicación |
| docs/evidencias | Reportes de ejecución, capturas sin contraseña y estado verificable de servicios |

No se cambiaron los 18 originales de Contexto. No se instalaron herramientas globales ni se modificó Windows.

## Autenticación y autorización

FastAPI recibe JSON y normaliza únicamente el correo. Valida campos obligatorios y busca al usuario real de PostgreSQL. Verifica el hash Argon2id y el estado activo; correo inexistente, contraseña incorrecta o cuenta inactiva generan exactamente HTTP 401 y `Correo o contraseña incorrectos`. Para correos inexistentes se verifica un hash señuelo con el mismo costo. Los errores de validación no incluyen el payload, contraseña ni valores privados.

Argon2id utiliza 64 MiB, tres iteraciones y paralelismo uno, con salt gestionado por la biblioteca. No se guardan claves en texto plano. Se mantuvieron los hashes existentes sin reescritura automática al iniciar sesión. La decisión se sustenta en la [guía OWASP de almacenamiento de contraseñas](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html).

Se eligió **sesión opaca persistida** en lugar de JWT: HU-03 admite sesión o token y el usuario autorizó seleccionar y justificar la alternativa. El informe previo recomendaba JWT como posibilidad; esta decisión concreta se registra aquí. La solución evita una clave de firma adicional y permite revocación inmediata. El identificador aleatorio de 256 bits solo viaja en cookie HttpOnly; en PostgreSQL se guarda su SHA-256, no el identificador utilizable. La decisión se alinea con la separación entre cookie e información server-side descrita en [OWASP Session Management](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html).

La sesión tiene vencimiento absoluto de 60 minutos por defecto, configurable entre uno y 480. La cookie es host-only, Path=/api/v1, HttpOnly y SameSite=Strict local. Cada petición protegida vuelve a leer sesión, vencimiento/revocación, cuenta activa y rol vigente de BD. El navegador no determina permisos. Una nueva autenticación rota la cookie anterior del mismo navegador. Logout revoca la sesión y elimina la cookie; reutilizar la cookie anterior devuelve 401. El cierre se comunica a otras pestañas del mismo origen sin transmitir credenciales.

Login/logout requieren Origin exacto de la lista permitida. CORS usa orígenes concretos y credenciales, sin wildcard. Respuestas privadas no-store/no-cache. El frontend no guarda token o contraseña en localStorage/sessionStorage ni obtiene un token en JSON. Se vacía el campo contraseña tras éxito o rechazo. No se registran payloads, contraseñas o cookies en logs.

## Endpoints

| Método y ruta | Acceso y resultado |
|---|---|
| GET /health | Público; proceso operativo, sin datos privados |
| GET /health/ready | Público; conexión y migración actual, sin URL/credenciales |
| POST /api/v1/auth/login | Origin permitido y credenciales; cookie de sesión más identidad propia y destino |
| GET /api/v1/auth/me | Sesión válida; identidad propia, rol y marca demo |
| POST /api/v1/auth/logout | Origin permitido; 204, revoca si corresponde y elimina cookie; idempotente |
| GET /api/v1/access/VERIFIER | Solo Verificador; 401 anónimo, 403 otros roles |
| GET /api/v1/access/SUPERVISOR | Solo Supervisor/Editor; mismos controles |
| GET /api/v1/access/ADMIN | Solo Administrador; mismos controles |

Los tres endpoints de área comparten una ruta parametrizada con validación estricta de rol; solo prueban acceso y devuelven identidad propia. No son una implementación de administración, supervisión operativa o jerarquías. No existe endpoint público de registro o gestión de usuarios.

Destinos: Verificador → /verificacion; Supervisor/Editor → /supervision; Administrador → /administracion. Una URL de otro rol consulta al backend y muestra acceso no autorizado. Sin sesión válida se redirige a /ingresar. /estado conserva el diagnóstico público de HU-01/02, sin mostrar usuarios o casos.

## Persistencia y conservación de datos

La migración 0002_auth_sessions se ejecutó contra PostgreSQL real. Añade auth_sessions y users.is_demo=false; conserva las ocho tablas anteriores, PK/FK, roles, contraseñas y contenidos existentes. No se ejecutó downgrade, borrado de volúmenes o limpieza de datos de aplicación.

Se crearon únicamente tres cuentas demo nuevas solicitadas; la segunda preparación las conservó, demostrando idempotencia. El preparador rechaza conflictos con cuentas no-demo o roles distintos antes de escribir. El restablecimiento solo cambia hashes de esas cuentas marcadas y revoca sus sesiones cuando se invoca --reset. No reactiva cuentas ni altera roles.

Las pruebas usan esquemas aleatorios propios, migraciones desde cero y conexiones reales. Sus mutaciones de rol, desactivación y restablecimiento pertenecen exclusivamente a fixtures aisladas; no se realizaron sobre usuarios de aplicación. Los recursos temporales propios se limpian al finalizar.

## Pruebas ejecutadas

| Grupo | Resultado |
|---|---|
| Backend HU-01/02/03 | 38 aprobadas: 15 previas y 23 nuevas |
| Frontend unitario | 7 aprobadas: cuatro previas y tres nuevas |
| E2E fundamentos | 2 aprobadas, desktop/móvil, contra servicios principales reales |
| E2E HU-03 | 8 aprobadas, desktop/móvil, tres roles y errores, sin interceptar respuestas |
| Total | **55 aprobadas**, sin fallos ni omitidas |
| Migraciones | 0002_auth_sessions (head); alembic check sin drift |
| Compilación/calidad | TypeScript/Vite, compileall, Ruff y pip check correctos |
| Seguridad de dependencias frontend | npm audit: cero vulnerabilidades al cierre |

Cobertura: login válido en tres roles; contraseña incorrecta; correo inexistente; cuenta inactiva; campos ausentes/malformados; acceso anónimo a identidad y a cada rol; todos los cruces de rol denegados; logout/replay de cookie; expiración; desactivación; lectura de rol vigente; hash Argon2id y digest de sesión tras reconexión; rotación; Origin ajeno/ausente; límite local de intentos; cookie Secure obligatoria en producción; seed idempotente, conflicto sin sobrescritura y reset que revoca sesiones.

Los dobles HTTP se limitan a tests unitarios React para comprobar interacción/mensajes, no a pruebas de autenticación. Backend y E2E usan PostgreSQL y hashing reales. El test de conflicto selecciona una cuenta de fixture mediante configuración temporal de memoria; no sustituye la BD. El runner E2E genera contraseñas solo en memoria y las comunica a sus procesos por entorno privado; no produce archivos de claves ni traces/videos. Las capturas se toman con contraseña vacía o sesión ya iniciada. El XML se sanitiza también ante un eventual fallo.

Evidencias: [backend](evidencias/hu03-backend-tests.xml), [frontend](evidencias/frontend-tests.xml), [E2E HU-03](evidencias/hu03-e2e-tests.xml), [E2E fundamentos](evidencias/e2e-tests.xml), [servicios/versiones/esquema](evidencias/verificacion-servicios.json), [auditoría npm](evidencias/npm-audit.json). Capturas: [login desktop](evidencias/hu03-login-1280.png), [login móvil](evidencias/hu03-login-390.png), [verificador](evidencias/hu03-verifier-1280.png), [supervisor](evidencias/hu03-supervisor-1280.png) y [administrador](evidencias/hu03-admin-1280.png).

## Inicio y cuentas para el profesor

Desde PowerShell, con Docker Desktop abierto, aplicar el entorno según README si es una instalación nueva. En la instalación actual:

```powershell
Set-Location 'C:\Users\PC\Desktop\TESIS APLICACION'
docker compose up -d --wait
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.lock
.\.venv\Scripts\python.exe -m pip install --no-deps -e backend
.\scripts\frontend.ps1 install
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:create_app --factory --app-dir backend --host 127.0.0.1 --port 18080 --reload
```

En otra terminal, misma carpeta: `.\scripts\frontend.ps1 dev`. Abrir **http://127.0.0.1:5173/ingresar**, usando el mismo host 127.0.0.1 para API y frontend. El diagnóstico sigue en /estado. No abrir un segundo servidor en un puerto ya utilizado; los servicios de esta entrega se dejaron iniciados.

Las cuentas ya existen con estas identidades de prueba:

| Rol | Correo |
|---|---|
| Verificador | demo.verificador@tp1.invalid |
| Supervisor/Editor | demo.editor@tp1.invalid |
| Administrador | demo.admin@tp1.invalid |

**Antes de usarlas por primera vez, define sus contraseñas en una terminal interactiva**:

```powershell
.\.venv\Scripts\python.exe -m app.demo_accounts --reset
```

Se solicitan y confirman tres contraseñas con entrada oculta, entre 12 y 128 caracteres. No hay contraseñas predeterminadas ni recuperables de archivos: las claves iniciales fueron aleatorias, no se imprimieron ni conservaron. No use claves personales. El comando sin --reset crea las faltantes y conserva las existentes. --random crea faltantes con claves no recuperables, útil para preparación automatizada; no reemplaza definirlas para uso humano. El CLI rechaza entrada no interactiva para contraseñas y solo funciona en ENVIRONMENT=development.

Demostración sugerida:

1. Abrir /estado, comprobar conexión real y revisión aplicada.
2. Abrir /ingresar; enviar vacío y mostrar ambos obligatorios.
3. Probar contraseña incorrecta y correo inexistente: mismo mensaje genérico.
4. Ingresar con Verificador y verificar correo/rol y destino; recargar para recuperar sesión.
5. Escribir /administracion: acceso denegado; volver a su área.
6. Cerrar sesión y abrir directamente /verificacion: vuelve a login. La API devuelve 401 sin cookie válida.
7. Repetir con Supervisor/Editor y Administrador, mostrando destino permitido y rechazo de otro rol.
8. Ejecutar tests para evidenciar hash/digest, expiración, revocación y persistencia reales sin enseñar secretos.

Comandos de pruebas:

```powershell
.\.venv\Scripts\python.exe -m pytest -c backend/pyproject.toml backend/tests -q --junitxml=docs/evidencias/hu03-backend-tests.xml
.\scripts\frontend.ps1 test
.\scripts\frontend.ps1 build
.\scripts\e2e.ps1
.\.venv\Scripts\python.exe scripts/run-auth-e2e.py
.\.venv\Scripts\python.exe scripts/verify-foundation.py
```

El runner auth inicia y termina sus servidores temporales 18081/5174 y limpia su propio esquema; no toca los principales 18080/5173 ni datos existentes. Detener principales con Ctrl+C en sus terminales y `docker compose stop`, conservando volúmenes.

## Matriz de aceptación y escenarios originales

Descripción literal: Como usuario registrado del sistema, quiero iniciar sesión con mi correo y contraseña, para acceder únicamente a las funciones autorizadas para mi rol.

| CA original | Resultado | Evidencia |
|---|---|---|
| CA01 El formulario de acceso solicita correo electrónico y contraseña y distingue los campos obligatorios. | Cumplido | Labels/required, errores UI y validación backend; tests de campos y E2E vacío |
| CA02 El backend valida las credenciales y crea una sesión o token de acceso para un usuario autorizado. | Cumplido | Login real en tres roles, Argon2id, cookie y fila de sesión en PostgreSQL; test de reconexión y recarga E2E |
| CA03 Se informa un error comprensible cuando las credenciales son incorrectas sin indicar qué dato falló. | Cumplido | Mismo 401/body en incorrecta, inexistente e inactiva; UI error genérico y E2E |
| CA04 Las pantallas y operaciones protegidas no son accesibles para quien no tenga una sesión válida. | Cumplido | Anónimo/expirado/revocado/inactivo rechazados; rutas directas redirigen; acceso entre roles 403; replay tras logout 401 |
| CA05 El acceso exitoso dirige al usuario a una vista permitida para su rol. | Cumplido | Tres destinos verificados en escritorio y móvil; cada área exige permiso backend |

**Escenario 1. Acceso correcto.** DADO tengo una cuenta registrada y activa; CUANDO ingreso credenciales válidas y selecciono Ingresar; ENTONCES accedo a una pantalla autorizada para mi rol. Cumplido: parametrización backend y seis recorridos navegador de tres roles × dos tamaños.

**Escenario 2. Credenciales incorrectas.** DADO estoy en la pantalla de inicio; CUANDO ingreso una contraseña incorrecta; ENTONCES el sistema rechaza el acceso y muestra un mensaje genérico. Cumplido: test de errores equivalentes y dos recorridos E2E de errores; no se crea cookie exitosa.

**Escenario 3. Acceso sin sesión.** DADO no he iniciado sesión; CUANDO intento abrir directamente una pantalla protegida; ENTONCES el sistema impide el acceso y solicita autenticación. Cumplido: cuatro endpoints protegidos rechazan anónimo y navegador redirige desde URL protegida antes/después de logout.

Requisitos adicionales autorizados: logout funcional, cuentas de prueba idempotentes, hash seguro, roles en backend y responsive: verificados. Pendientes dentro de HU-03: ninguno detectado. La conformidad del equipo queda sujeta a su revisión de esta entrega.

## Límites y decisiones para Azure

- HTTP y Secure=false se permiten solo para desarrollo local loopback. Producción exige ENVIRONMENT=production, Secure=true, HTTPS y orígenes configurados.
- Se recomienda frontend/API bajo mismo sitio o proxy /api. SameSite=None solo se admite con Secure; cookies entre sitios pueden ser bloqueadas por el navegador. No se afirma despliegue Azure probado: no hay suscripción ni recursos contratados.
- El límite de 30 intentos por minuto/IP es por proceso, con memoria acotada. Revisar protección distribuida y confianza en cabeceras de proxy antes de exposición pública.
- Las sesiones vencidas/revocadas no se limpian automáticamente todavía. Definir retención operativa antes de producción; no se añadió scheduler/cola innecesaria.
- No hay contraseña recuperable de demostración: el equipo debe definirla con --reset. No se incluyó recuperación por correo, registro público, MFA, HU-04 o HU-05.
- Permanece el aviso de deprecación del TestClient de Starlette sobre httpx y el aviso de colores de terminal Playwright; no son fallos de los tests.

HU-01 y HU-02 permanecen operativas; HU-03 queda lista para revisión. No se inicia HU-04 automáticamente.
