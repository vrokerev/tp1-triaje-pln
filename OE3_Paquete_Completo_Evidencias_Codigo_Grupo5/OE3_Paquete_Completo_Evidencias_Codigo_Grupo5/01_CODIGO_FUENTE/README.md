# TP1 ISW · Registro, integración y normalización estricta de PLN

**HU-15 COMPLETADA:** puntaje normalizado de 0 a 100 desde PostgreSQL, presentado como «N de 100» junto a la prioridad HU-14. Resultado, detalle y consulta individual comparten el mismo dato. Cero válido se distingue de ausencia; pendientes e inválidos no reciben puntuaciones por defecto. El puntaje orienta revisión humana, no es probabilidad/porcentaje de falsedad ni certeza factual. No se implementa HU-16.

Principal: http://127.0.0.1:5173/ingresar. Demo controlada: http://127.0.0.1:5176/ingresar, con cuentas y 18 casos anteriores conservados. HU-15 consulta los cinco casos preparados sin registrar ni volver a procesarlos. [ENTREGA_HU15.md](docs/ENTREGA_HU15.md) contiene criterios, contratos, pruebas y guion. [ESTADO_GLOBAL_HU01_HU15.md](docs/ESTADO_GLOBAL_HU01_HU15.md) distingue completas/parciales y pendientes reales. **HU-06 y HU-12 COMPLETADAS; HU-09 sigue PARCIAL**. HU-12 acredita dos respuestas autenticas HTTP 200. El caso real AN-000000000016 fue INVALID para HU-13, sin prioridad/score validado. Las dos llamadas autorizadas ya se consumieron; no restablecer el presupuesto ni repetir inferencias. [Cierre real HU-12](docs/CIERRE_HU12_FOUNDRY_REAL.md). Estado vigente: 14 completas, una parcial; 892 pruebas aprobadas (542 backend, 164 frontend, 186 Chromium). Contraseñas exclusivamente en `docs/local/ACCESOS_DEMO_LOCAL.txt`, excluido de Git.

Bandeja e Historial ya consultan colecciones reales y paginadas de casos propios en PostgreSQL, con acciones de lectura y tablas responsive. Prompt `tp1-triage-v2` preparado y probado offline; falta autorizacion adicional del titular para UNA inferencia nueva. La clave existente fue aceptada por metadata (200 frente a 401 sin credencial). El caso historico 16 no cambia. [Cierre integral vigente](docs/CIERRE_INTEGRAL_HU01_HU15.md). Los apartados historicos conservan sus estados de entrega; no sustituyen el estado vigente de este parrafo.

## Requisitos en Windows

- Python 3.12 (verificado con 3.12.4), Git y Docker Desktop con motor Linux encendido.
- Docker Compose disponible mediante `docker compose`.
- Node portable del proyecto 24.22.1, preparado por el script de abajo. No cambia el Node global. Descarga desde nodejs.org con SHA-256 verificado, sin instalador ni modificación permanente del PATH.
- Conectividad para descargar dependencias e imágenes en la instalación inicial. No requiere Azure.

Todos los comandos siguientes se ejecutan en PowerShell desde:

```powershell
Set-Location 'C:\Users\PC\Desktop\TESIS APLICACION'
```

No es necesario activar el entorno virtual ni cambiar la política de ejecución de Windows. Si Windows bloquea un script, usar una excepción solo para ese proceso, por ejemplo `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\setup-local.ps1`; no se requiere `Set-ExecutionPolicy` persistente.

## Instalación reproducible

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r .\backend\requirements.lock
.\.venv\Scripts\python.exe -m pip install --no-deps -e .\backend
.\scripts\setup-node.ps1
.\scripts\setup-local.ps1
.\scripts\frontend.ps1 install
docker compose up -d --wait
.\.venv\Scripts\python.exe -m alembic -c .\backend\alembic.ini upgrade head
.\.venv\Scripts\python.exe -m alembic -c .\backend\alembic.ini current
.\.venv\Scripts\python.exe -m app.demo_credentials
.\.venv\Scripts\python.exe -m app.demo_supervisor
```

`setup-local.ps1` genera `.env` privado con secretos aleatorios exclusivamente locales y `frontend/.env` con URL pública de API. Conserva archivos existentes; no imprime secretos. `.env.example` y `frontend/.env.example` son plantillas sin credenciales reales. No copiar secretos a Git, frontend, capturas o informes. No borrar/regenerar `.env` si ya existe un volumen PostgreSQL: la contraseña inicial del volumen no cambia por editar la variable.

PostgreSQL escucha solo en `127.0.0.1:55432`; Azurite Blob solo en `127.0.0.1:10000`. Son servicios locales con volúmenes persistentes de Compose. Azurite emula la API de objetos, no es Azure cloud. Se utiliza para los archivos reales de HU-09 y para pruebas de almacenamiento; la comprobación de Azure cloud de HU-09 permanece pendiente.

## Iniciar y detener

Terminal 1, backend:

```powershell
Set-Location 'C:\Users\PC\Desktop\TESIS APLICACION'
.\.venv\Scripts\python.exe -m uvicorn app.main:create_app --factory --app-dir backend --host 127.0.0.1 --port 18080 --reload --no-access-log
```

Terminal 2, frontend:

```powershell
Set-Location 'C:\Users\PC\Desktop\TESIS APLICACION'
.\scripts\frontend.ps1 dev
```

Abrir [frontend](http://127.0.0.1:5173), [salud API](http://127.0.0.1:18080/health), [conectividad y migración](http://127.0.0.1:18080/health/ready) y [OpenAPI](http://127.0.0.1:18080/docs). `/health` prueba proceso; `/health/ready` ejecuta SELECT real y comprueba la revisión Alembic. No crea tablas automáticamente. La UI solo indica entorno conectado cuando ambas consultas reales pasan.

Usar **127.0.0.1** tanto en frontend como en backend durante desarrollo. No mezclar localhost con 127.0.0.1: la cookie SameSite protege por sitio. La portada abre login; [estado del entorno](http://127.0.0.1:5173/estado) mantiene la pantalla diagnóstica de HU-01/02.

Detener frontend/backend: `Ctrl+C` en cada terminal. Detener PostgreSQL/Azurite conservando datos:

```powershell
docker compose stop
# Para volver a iniciarlos:
docker compose up -d --wait
```

`docker compose down` elimina contenedores/red del proyecto y conserva los volúmenes. No usar eliminación de volúmenes para detenerlo. Cualquier borrado de datos requiere decisión y respaldo explícitos.

## Verificación y pruebas

Con PostgreSQL/Azurite encendidos y migración aplicada:

```powershell
.\.venv\Scripts\python.exe -m alembic -c .\backend\alembic.ini check
.\.venv\Scripts\python.exe -m pytest -c .\backend\pyproject.toml .\backend\tests -v -s --junitxml=docs/evidencias/backend-tests.xml
.\.venv\Scripts\python.exe -m ruff check .\backend\app .\backend\migrations .\backend\tests
.\.venv\Scripts\python.exe -m compileall -q .\backend\app .\backend\migrations .\backend\tests
.\scripts\frontend.ps1 test
.\scripts\frontend.ps1 build
.\scripts\frontend.ps1 audit
```

Los tests de integración crean un esquema aleatorio `tp1_test_<uuid>` en PostgreSQL, aplican la migración desde cero, hacen INSERT/COMMIT y leen tras reconectar. Comprueban FK, restricciones y almacenamiento real de bytes en Azurite. Limpian exclusivamente ese esquema y el contenedor efímero que crean; no tocan tablas de aplicación ni archivos del usuario. Los datos de prueba están identificados como tales y no se presentan como casos de negocio reales. No se usa SQLite ni una respuesta simulada para afirmar persistencia.

Pruebas E2E con ambos servidores encendidos; Chromium se descarga en `.local/playwright` del proyecto, sin instalación global:

```powershell
.\scripts\e2e.ps1 -InstallBrowser
.\scripts\e2e.ps1
```

El test E2E de fundamentos ejecuta escritorio y móvil contra API/BD reales, sin interceptar respuestas. Los tests unitarios React que usan dobles HTTP verifican interacciones/mensajes, no acreditan persistencia o autenticación real.

Pruebas HU-03 a HU-12 de navegador en esquema PostgreSQL y servidores temporales propios (puertos 18081/5174, sin tocar los datos de aplicación; ejecutar secuencialmente):

```powershell
.\.venv\Scripts\python.exe .\scripts\run-auth-e2e.py
.\.venv\Scripts\python.exe .\scripts\run-auth-e2e.py --admin
.\.venv\Scripts\python.exe .\scripts\run-auth-e2e.py --supervision
.\.venv\Scripts\python.exe .\scripts\run-auth-e2e.py --responsive
.\.venv\Scripts\python.exe .\scripts\run-auth-e2e.py --text
```

El runner genera claves aleatorias solo en memoria, migra un esquema aislado, prueba los tres roles y elimina exclusivamente sus recursos de prueba. No guarda claves, cookies, traces o videos. Las capturas se toman sin contraseña y el XML se sanitiza. Requiere haber instalado Chromium con `scripts/e2e.ps1 -InstallBrowser`. Los servidores temporales se terminan al finalizar; los servicios principales siguen funcionando.

## HU-03 y cuentas locales de demostración

El sistema valida credenciales en PostgreSQL. Usa Argon2id y cookie HttpOnly con identificador aleatorio; guarda solo SHA-256 del identificador de sesión. La cookie vence en 60 minutos y el logout revoca el registro en BD. No se guardan tokens en localStorage/sessionStorage. Solo `/health`, `/health/ready` y los recursos estáticos de la SPA son públicos; los endpoints de identidad y de cada área requieren sesión válida.

Cuatro cuentas identificadas como **datos de prueba**:

| Rol | Correo |
|---|---|
| Verificador | demo.verificador@tp1.invalid |
| Supervisor/Editor | demo.editor@tp1.invalid |
| Supervisor/Editor (segunda cuenta demo) | demo.editor2@tp1.invalid |
| Administrador | demo.admin@tp1.invalid |

**Las cuatro cuentas ya están preparadas y verificadas con login real. Las tres anteriores conservaron sus contraseñas.** Abra [inicio de sesión](http://127.0.0.1:5173/ingresar) y consulte las claves únicamente en el archivo privado local:

`C:\Users\PC\Desktop\TESIS APLICACION\docs\local\ACCESOS_DEMO_LOCAL.txt`

Contiene URL, rol, correo, contraseña e instrucciones. Está fuera de Git y su DACL permite acceso únicamente al usuario local. No adjuntarlo a la entrega ni compartir capturas de su contenido. No es necesario crear cuentas ni definir claves manualmente.

Para preparar otro entorno local, o reparar las tres cuentas demo después de una demostración:

```powershell
.\.venv\Scripts\python.exe -m app.demo_credentials
```

Genera claves criptográficas de 32 caracteres y guarda solo Argon2id en PostgreSQL. Es idempotente: reutiliza la clave privada si coincide con el hash; no duplica usuarios ni invalida sesiones sin necesidad. Solo crea/repara las tres direcciones demo, restaura sus roles y estado activo y revoca sus sesiones si cambia una clave o repara su estado/rol. Una cuenta no-demo con el mismo correo aborta toda la operación. Solo funciona en `ENVIRONMENT=development`; falla antes de escribir claves si no puede restringir el directorio privado. No expone registro público.

Verificación automática de las cuentas preparadas (con frontend/backend iniciados; no cambia sus roles):

```powershell
.\.venv\Scripts\python.exe .\scripts\verify-demo-accounts.py
```

Comprueba las cuatro cuentas: hash/estado/rol en PostgreSQL, login HTTP y navegador, acceso permitido, denegación de otros roles, logout y rechazo de la cookie revocada. La evidencia pública contiene solo resultados, nunca claves ni cookies. Compara además la firma local de las tres cuentas anteriores para acreditar que sus credenciales y roles se conservaron.

La segunda cuenta se prepara con `.\.venv\Scripts\python.exe -m app.demo_supervisor`. Crea únicamente `demo.editor2@tp1.invalid` con Argon2id y clave criptográfica de 32 caracteres, añadida al mismo archivo privado. No cambia las primeras tres cuentas ni rota claves existentes. Es idempotente: si la segunda cuenta ya existe y su clave privada es verificable, la conserva. Si hay conflicto con una cuenta no-demo, rol/estado inesperado o falta la clave privada existente, aborta sin sobrescribirla. El preparador anterior conserva esta entrada adicional cuando actualiza el archivo.

Si se pierde el archivo privado, ejecutar de nuevo `app.demo_credentials`: generará otras claves exclusivamente para esas tres cuentas demo y revocará sus sesiones previas. El comando interactivo antiguo `app.demo_accounts --reset` sigue disponible por compatibilidad, pero no actualiza este archivo; si se utiliza, ejecutar después el preparador automático para recuperar un archivo coherente.

Demostración HU-04: ingresar como Administrador → `/administracion` → cambiar la cuenta demo Verificador a Supervisor/Editor → confirmar → recargar → mostrar el historial → restaurarla a Verificador. Cerrar sesión e ingresar con Verificador o Supervisor/Editor; `/administracion` debe mostrar acceso no autorizado. No cambie la cuenta demo Administrador durante la demostración; el backend protege al último administrador activo.

## HU-04: administración real

`GET /api/v1/users`, `PATCH /api/v1/users/{id}/role` y `GET /api/v1/users/role-history` requieren Administrador. PATCH recibe `role` (`VERIFIER`, `SUPERVISOR`, `ADMIN`) y opcionalmente `expected_role` para detectar cambios concurrentes obsoletos. Los errores 401/403/404/409/422/503 no exponen datos sensibles. La respuesta de usuario nunca incluye hashes. El historial admite `user_id` y `limit` (1–100).

Cada cambio efectivo confirma usuario y auditoría en una sola transacción. Una repetición sin cambio no agrega eventos. El backend recupera el rol actual en PostgreSQL en cada solicitud: una sesión abierta obtiene sus nuevos permisos sin esperar a expirar. Un bloqueo de tabla serializa las modificaciones y protege al último administrador incluso con peticiones simultáneas. Los vínculos de supervisión gestionados por HU-05 se conservan; los cambios incompatibles se rechazan. Después de asignar supervisor, no se puede promover al verificador ni degradar al supervisor que todavía tiene verificadores asociados.

La UI confirma antes de guardar, evita envíos repetidos, indica carga/éxito/error y permite actualizar. En móvil las tablas tienen desplazamiento horizontal interno; la página no se desborda. El historial muestra los últimos 100 cambios en hora de Perú. Se reutilizan `users` y `audit_logs`: no se necesita una migración nueva; Alembic sigue en `0002_auth_sessions` y `alembic check` pasa.

## HU-05: supervisores y verificadores

Dentro de Administración se incluye **Supervisores y verificadores**. Muestra cada Verificador y su supervisor vigente o «Sin supervisor», los candidatos con rol Supervisor/Editor, confirmación, carga, éxito y errores. Los candidatos se consultan en PostgreSQL. En móvil la tabla tiene desplazamiento horizontal interno.

- `GET /api/v1/users/supervision`: snapshot de verificadores con supervisor actual y candidatos Supervisor/Editor; solo ADMIN.
- `PATCH /api/v1/users/{id}/supervisor`: solo ADMIN, Origin permitido y JSON con `supervisor_id` UUID y `expected_supervisor_id` UUID o null (campo obligatorio). Null significa que se observó inicialmente «Sin supervisor». Un conflicto de concurrencia devuelve 409; actualice la jerarquía antes de reintentar.

El backend valida existencia y roles de ambos usuarios, rechaza autoasignación, usuarios incompatibles y permisos insuficientes. Reutiliza `users.supervisor_id`, su FK y el bloqueo transaccional compartido con HU-04; relación y evento técnico se guardan juntos. No modifica contenido, análisis ni asignaciones de casos. Se conserva la revisión `0002_auth_sessions`, sin migración nueva. No hay desasignación/eliminación automática de relaciones.

Demostración: Administrador → Administración → Supervisores y verificadores → elegir `demo.editor@tp1.invalid` → Guardar supervisor → Confirmar asignación → recargar → elegir `demo.editor2@tp1.invalid` → guardar y recargar. Cerrar sesión e ingresar como Verificador: no puede administrar la jerarquía. Un rol incompatible se prueba mediante la prueba automatizada/API; la UI ofrece solo candidatos válidos. La conservación de análisis se acredita en PostgreSQL mediante pruebas aisladas y comparaciones de datos previos; el registro y detalle privados de HU-07 a HU-11 ya funcionan.

## HU-06: interfaz adaptable y límites funcionales

Layout, sidebar de escritorio, encabezado, menú móvil y controles de sesión compartidos. El menú cambia a diálogo móvil hasta 900 px; tiene cierre con Escape, foco visible y recorrido de teclado. Las confirmaciones HU-04/05 usan el mismo componente accesible, con foco inicial en Cancelar, recorrido Tab/Shift+Tab y retorno al botón de origen. Las tablas operativas mantienen desplazamiento interno; los controles táctiles tienen altura mínima de 44 px.

| Ruta | Presentación y acceso |
|---|---|
| `/ingresar` | Inicio/login real, público |
| `/inicio` | Inicio autenticado común |
| `/verificacion` | Área Verificador existente, conservada |
| `/bandeja`, `/procesamiento`, `/resultado`, `/historial` | Presentaciones futuras; sesión válida. Procesamiento puede consultar el caso propio pendiente con `?contenido=UUID`; no ejecuta PLN |
| `/nuevo-analisis` | Formulario de texto funcional, solo Verificador |
| `/contenidos/:id` | Detalle recuperado de PostgreSQL, solo el Verificador creador |
| `/supervision` | Área exclusiva Supervisor/Editor; gestión de casos pendiente |
| `/administracion` | Solo ADMIN; usuarios, roles, historial de roles y supervisores reales |

Las restricciones siguen comprobándose en FastAPI. Nuevo análisis habilita Texto, Enlace y Archivo/imagen con contexto opcional; HU-11 muestra código y fecha persistentes. Procesamiento conserva el estado pendiente y Resultado sigue pendiente. Bandeja permite consultar individualmente un código propio; listado, filtros e Historial general siguen pendientes. La matriz HU-06 continúa PARCIAL.

HU-06 **no está DONE**: E3 exige consultar registros/acciones de una Bandeja o Historial real. Esa evidencia y las acciones esenciales de vistas futuras siguen dependiendo de las siguientes HU. Las pruebas de tablas administrativas acreditan su adaptación actual, pero no sustituyen el escenario original.

HU-06 se entregó con 156 pruebas aprobadas. HU-07 elevó históricamente la verificación a **200 aprobadas** (105 backend, 39 frontend y 56 E2E). Se conserva la matriz de cinco anchos y reflujo equivalente a 200 %; no se presenta como zoom nativo. Las 10 E2E nuevas registran/recuperan texto real y prueban permisos, red e idempotencia en 360, 390, 768, 1280 y 1440 px. Se añaden ocho capturas de registro/confirmación/detalle/estado pendiente a 390/1280 px.

```powershell
.\.venv\Scripts\python.exe scripts/verify-hu07-preservation.py
.\.venv\Scripts\python.exe scripts/verify-hu07-delivery.py
```

Los comandos históricos HU-07 comparan registros preexistentes y credenciales con firmas privadas, permitiendo nuevas altas de contenido; excluyen sesiones creadas/revocadas por las comprobaciones. Si cambia legítimamente roles o relaciones, la comparación detectará esos cambios y no debe interpretarse como una regresión automática. El segundo corresponde a conteos de la entrega HU-07. Para la batería actual usar verify-hu11-delivery.py al final de este README. No restablecen cuentas ni datos; los verificadores HU-06 anteriores quedan como herramientas de la entrega histórica.

## HU-07: registrar y recuperar texto

Abrir `/ingresar` con la cuenta Verificador → Nuevo análisis → Texto → escribir o pegar contenido → **Registrar contenido**. Se muestra «Contenido registrado correctamente. Análisis de PLN pendiente», UUID internos y enlaces **Abrir contenido registrado** y **Continuar al procesamiento**. El detalle vuelve a consultar PostgreSQL y sigue disponible después de recargar. El registro no llama a Foundry ni calcula prioridades, scores o decisiones editoriales. HU-12 permite solicitar por separado el transporte PLN, con configuración y autorización válidas.

- `POST /api/v1/contents/text`: sesión VERIFIER, Origin permitido y JSON `{raw_text, idempotency_key}`. Crea Content + Analysis pendiente en una sola transacción; 201 en creación, 200 en reintento idéntico.
- `GET /api/v1/contents/{content_id}`: sesión VERIFIER y propiedad del registro; ajeno/inexistente devuelve el mismo 404. Supervisor/Administrador reciben 403. El creador se toma de la sesión, nunca del navegador.

Máximo 100 000 caracteres Unicode; el límite de transporte es 1 500 000 bytes, incluso sin Content-Length. Se rechazan vacío, solo espacios, NUL y Unicode inválido; se conserva el texto enviado sin trim/normalización. HTML se almacena/presenta como texto literal.

Una clave UUID se conserva en memoria mientras se reintenta el mismo texto. UNIQUE en `Analysis.idempotency_key` evita duplicados incluso concurrentes; cambiar el texto o iniciar explícitamente **Registrar otro contenido** crea una acción nueva. No se deduplican globalmente textos iguales. Al fallar se conserva el formulario; no se guardan borradores ni textos en localStorage/sessionStorage. Una recarga completa pierde un borrador o clave todavía no confirmados: copie el texto antes de abandonar un envío incierto.

Se reutilizan las tablas existentes. El caso tiene estado `PENDING`, sin prioridad/score/modelo; `internal/<UUID>` conserva su función técnica. HU-11 añade por migración un `formal_code` independiente y muestra su fecha de creación. El detalle y la consulta individual desde Bandeja no implementan listados, búsqueda avanzada, Historial ni asignación de casos.

```powershell
.\.venv\Scripts\python.exe scripts/verify-hu07-preservation.py
.\.venv\Scripts\python.exe scripts/verify-hu07-delivery.py
```

## Configuración de sesión y futuro despliegue

Variables no secretas opcionales: `ENVIRONMENT=development`, `SESSION_COOKIE_SECURE=false`, `SESSION_COOKIE_SAMESITE=strict`, `SESSION_TTL_MINUTES=60`. En producción debe usarse `ENVIRONMENT=production`, `SESSION_COOKIE_SECURE=true`, HTTPS y CORS_ORIGINS concretos. El backend rechaza configuración productiva sin cookie Secure. No requiere clave JWT porque la sesión es opaca y se valida en PostgreSQL.

Se recomienda alojar frontend y API bajo el mismo sitio mediante dominio propio o proxy `/api`. Si se usan sitios diferentes, `SESSION_COOKIE_SAMESITE=none` requiere Secure y sigue vigente la validación estricta de Origin para POST y PATCH; las políticas de bloqueo de cookies de terceros de algunos navegadores hacen preferible mismo sitio. No hay dependencia de memoria del servidor para conservar sesiones, por lo que el almacenamiento compartido sirve para varias instancias Azure.

Login/logout requieren Origin permitido, con JSON y CORS credencializado. Las respuestas privadas llevan no-store. El límite de 30 intentos/minuto por IP es por proceso: antes de exposición pública revisar protección distribuida/proxy y retención de sesiones vencidas. No hay logs de contraseñas/cookies ni claves en el frontend.

## Alternativa sin Docker

No se instaló PostgreSQL global ni se modificaron servicios de Windows. Si Docker no está disponible, el equipo debe autorizar/realizar la instalación de PostgreSQL 17 con su instalador o distribución aprobada. Crear una base y usuario locales, copiar `.env.example` a `.env` y configurar `DATABASE_URL=postgresql+psycopg://USUARIO:CLAVE@127.0.0.1:5432/BASE` con valores privados; codificar caracteres reservados de URL. Luego usar los mismos comandos Alembic/backend/frontend. El usuario de pruebas necesita permiso CREATE sobre la base para su esquema aislado; el runtime productivo no debe tener ese privilegio.

Para E3 de HU-02 también se requiere un almacén de objetos local. Sin Docker, se puede instalar Azurite como dependencia local de herramientas (no global), ejecutarlo con una cuenta/clave local privada y configurar `AZURITE_CONNECTION_STRING`. No declarar E3 verificado con solo escribir una URL inventada. Esta alternativa está documentada, pero la evidencia de esta entrega corresponde a Compose, no a una instalación nativa que no se ejecutó.

## Estructura y responsabilidades

```text
Contexto/                     documentos originales, sin modificar
frontend/                     React, estilos, cliente health y pruebas UI
backend/app/core/config.py    configuración validada sin exponer secretos
backend/app/database.py       Base SQLAlchemy y motor PostgreSQL
backend/app/models.py         ocho entidades y restricciones físicas
backend/app/main.py           composición FastAPI, salud y routers protegidos
backend/app/auth/             hashing, sesiones, roles y permisos HU-03
backend/app/admin/            consulta, cambio transaccional y auditoría HU-04
backend/app/admin/supervision.py  consulta y relación Supervisor–Verificador HU-05
backend/app/demo_credentials.py  preparación automática de demos, solo local
backend/app/demo_supervisor.py  segundo supervisor demo sin rotar claves anteriores
backend/migrations/           migración Alembic estática y versionada
backend/tests/                configuración/API, PostgreSQL y objetos
tests/e2e/                    recorrido real de frontend a BD
scripts/                      configuración y herramientas locales
docs/                         análisis, decisiones y evidencia
docs/local/                   credenciales privadas, excluidas de Git
compose.yaml                  PostgreSQL y Azurite locales
.gitignore                    excluye secretos, dependencias y datos locales
```

Los modelos preparan relaciones futuras sin implementar sus funcionalidades. HU-03 añade hashing, sesiones y permisos por rol; HU-04 reutiliza usuarios y auditoría existentes. Permisos por equipo/caso, extracción, asignación editorial, revisión inmutable y Foundry siguen pendientes de sus HU autorizadas. La migración 0002 añade auth_sessions y users.is_demo, sin eliminar datos ni reescribir contraseñas existentes.

Evidencia de conectividad y conservación de fuentes, con los servidores iniciados:

```powershell
.\.venv\Scripts\python.exe .\scripts\verify-foundation.py
```

## Git y cambios

Repositorio local preparado con `git init -b main`. Verificar `git status --short` y `git check-ignore .env frontend/.env .venv .tools .local`. No se creó un remoto ni se publicó nada. Contexto conserva sus bytes originales; se incluye como documentación fuente del proyecto. Los commits deben seleccionar archivos sin secretos y respetar el alcance aprobado. La versión ejecutada y resultados están en [el informe de entrega](docs/ENTREGA_HU01_HU02.md).


## HU-08: enlaces como fuente

**HU-08 completa; HU-06 sigue parcial.** Nuevo análisis → Enlace permite recuperar texto desde HTTP/HTTPS, revisarlo y adoptarlo explícitamente, o aportar texto manual ante fallos. URL original y procedencia se guardan con el caso `PENDING` en PostgreSQL. HU-07 sigue funcionando; no se ejecuta PLN ni se implementa HU-09.

Migración aditiva requerida: `.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini upgrade head`. Arrancar backend con `--no-access-log` para mantener la privacidad. La recuperación bloquea redes internas/metadatos, fija la IP validada, verifica TLS y valida cada redirección; límites de tiempo/tamaño/MIME. `LINK_RECEIPT_SECRET` es opcional en local y se configura como secreto compartido externo para múltiples workers.

Entrega, matriz de los cinco criterios, seguridad, 293 pruebas y guion del profesor: [docs/ENTREGA_HU08.md](docs/ENTREGA_HU08.md).

```powershell
# Suite HU-08 aislada; no ejecutar simultáneamente con otros runners E2E
.\.venv\Scripts\python.exe scripts/run-auth-e2e.py --url
# Demostración estable con HTTPS controlado y PostgreSQL aislado (5175/18082)
.\.venv\Scripts\python.exe scripts/run-link-demo.py
# En otra terminal, con la demo abierta
.\.venv\Scripts\python.exe scripts/verify-hu08-demo.py
```

Las mismas cuatro cuentas utilizan sus claves privadas existentes; no se regeneran. La demo no modifica la base principal y elimina solo su propio esquema temporal al detenerse con Ctrl+C. En la aplicación principal se conservan todas las defensas SSRF. El hostname de prueba solo funciona mediante la factory aislada, sin excepciones de producción. Evidencias previas conservadas en `docs/evidencias/baseline-hu07/`. Verificación vigente: `scripts/verify-hu08-delivery.py`; los informes HU-07 anteriores describen sus resultados históricos.


## HU-09 adjuntos PDF DOCX JPG PNG

**HU-09 PARCIAL: falta verificar CA02 en Azure Blob Storage cloud.** En local la modalidad Archivo / imagen ya valida, extrae, almacena realmente en Azurite y registra metadatos/caso PENDING en PostgreSQL; incluye descarga autenticada del original. Texto y Enlace permanecen funcionales. PDF/DOCX y OCR offline Windows de JPG/PNG verificados, sin PLN ni resultados de IA. HU-06 continúa parcial; HU-10 no implementada.

Actualizar dependencias del proyecto y aplicar la migración aditiva antes de iniciar:

```powershell
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.lock
.\.venv\Scripts\python.exe -m pip install --no-deps -e backend
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini upgrade head
# Con aplicación principal en 5173/18080, PostgreSQL y Azurite operativos:
.\.venv\Scripts\python.exe scripts/verify-hu09-demo.py
# E2E aislada; ejecutar secuencialmente con las demás suites:
.\.venv\Scripts\python.exe scripts/run-auth-e2e.py --file
.\.venv\Scripts\python.exe scripts/verify-hu09-preservation.py
.\.venv\Scripts\python.exe scripts/verify-hu09-delivery.py
```

Límite por defecto 10 MiB (`FILE_MAX_BYTES`); contenedor privado `BLOB_CONTAINER=tp1-uploads`. Local usa la conexión Azurite privada existente. Azure usa `BLOB_CONNECTION_STRING` privado/HTTPS; no colocar cadenas reales en Git. El binario no se guarda en PostgreSQL. PDF escaneado informa ausencia de texto seleccionable; no se hace OCR PDF. El OCR de imagen depende del motor instalado en Windows; en otro host se informa FAILED y hay que validar otro adaptador antes de prometer extracción.

[Entrega HU-09 con matriz y guion](docs/ENTREGA_HU09.md), [material ficticio listo](docs/material-prueba/hu09/README.md), [evidencias](docs/evidencias/hu09-verificacion.json). Verificación: 357 pruebas aprobadas (221 backend, 60 frontend, 76 Chromium). Las cuatro cuentas conservan sus claves/roles/relaciones. La comprobación de demostración crea únicamente seis casos ficticios idempotentes; sus enlaces privados aparecen en el JSON. Los originales de Contexto y las evidencias anteriores se conservan. No se publica el repositorio.


## HU-10 contexto del contenido

**HU-10 COMPLETA.** Nuevo análisis permite Origen, Autor, Canal y Motivo de revisión opcionales en Texto, Enlace y Archivo/imagen. Los datos se guardan en cuatro columnas existentes de Content, ligados al caso PENDING, y se recuperan en Información de contexto. Los campos ausentes muestran No especificado. Límites: 1000/300/300/2000 caracteres Unicode. No hay nueva migración ni dependencia: Alembic permanece en `0004_file_metadata`.

La idempotencia compara también el contexto: 200 para solicitud equivalente, 409 si la misma clave confirmada tiene otros valores, sin sobrescribir datos ni borrar un blob válido. Archivo utiliza `context_json` dentro del multipart para conservar saltos de línea; el almacenamiento sigue en cuatro columnas independientes, sin modificar el binario/hash. URL y procedencia automática/manual permanecen independientes del origen declarado. No se interpreta contexto mediante IA.

```powershell
# Con la aplicación principal en 5173/18080, PostgreSQL y Azurite activos
.\.venv\Scripts\python.exe scripts/verify-hu10-demo.py
# Suite nueva aislada; secuencial con los otros runners
.\.venv\Scripts\python.exe scripts/run-auth-e2e.py --context
.\.venv\Scripts\python.exe scripts/verify-hu10-preservation.py
.\.venv\Scripts\python.exe scripts/verify-hu10-delivery.py
```

[Entrega completa y guion](docs/ENTREGA_HU10.md), [evidencias](docs/evidencias/hu10-verificacion.json). Verificación vigente: **456 pruebas** (291 backend, 74 frontend, 91 Chromium), incluyendo las anteriores. La preparación crea cinco casos ficticios idempotentes, reutiliza el PDF HU-09 y verifica SQL/Azurite; no modifica cuentas, contraseñas, jerarquías ni contenidos históricos. No se regeneran archivos de muestra.

**HU-06 y HU-09 siguen PARCIALES** por sus pendientes anteriores; Azure cloud no fue verificado. No se implementa HU-11. Las entregas anteriores conservan resultados históricos y los originales regenerados están en `docs/evidencias/baseline-hu09/`. Use la aplicación principal para HU-10; la demo histórica HU-08 conserva su proceso anterior y no se usa para esta entrega. Git no incluye secretos ni se publica el repositorio.


## HU-11: identidad formal y demostración

Migración aditiva `0005_analysis_identity`: secuencia PostgreSQL, nuevo `formal_code` único e inmutable; conserva `code` técnico, UUID, fechas y relaciones. `Analysis.created_at` representa la creación del análisis (UTC); la interfaz muestra America/Lima. Los saltos de secuencia son válidos. Las fechas de inicio/final del PLN siguen sin asignar. La migración no admite eliminar automáticamente la identidad persistida mediante downgrade.

Las respuestas existentes de registro y detalle añaden `analysis_code` y `analysis_created_at`. `GET /api/v1/analyses/by-code/{code}` permite exclusivamente a un Verificador recuperar un caso propio; se accede desde Bandeja → Consultar análisis por código. El listado, filtros y el historial general permanecen pendientes.

```powershell
.\.venv\Scripts\python.exe scripts/run-auth-e2e.py --identity
.\.venv\Scripts\python.exe scripts/verify-hu11-demo.py
.\.venv\Scripts\python.exe scripts/verify-hu11-migration.py
.\.venv\Scripts\python.exe scripts/verify-hu11-preservation.py
.\.venv\Scripts\python.exe scripts/verify-hu11-delivery.py
```

El preparador HU-11 crea o recupera cuatro casos ficticios mediante la API con claves de idempotencia fijas por cuenta; no cambia credenciales. Las verificaciones de conservación requieren las firmas privadas `.local` capturadas antes de la migración en este equipo: no se distribuyen ni sirven como línea base reconstruida en otro equipo. Para una instalación limpia, las pruebas automatizadas de migración crean su propio esquema histórico aislado. Consulte [el guion, matriz y comandos de regresión completos](docs/ENTREGA_HU11.md).


## Entrega historica HU-12: entrega histórica de transporte PLN

Migración aditiva `0006_inference_transport`, sin cambios en UUID/código/fechas/contenido existentes. `POST /api/v1/analyses/{id}/run` admite solo `{}`, sesión VERIFIER, Origin y caso propio. `/status` y `/technical-result` son consultas privadas. En HU-12 una respuesta técnica quedaba `REQUESTED / RESPONSE_RECEIVED`; HU-13 añade ahora su normalización automática y los estados VALID/INVALID/ERROR. Los fallos se conservan; no hay reenvío automático ni reintento avanzado HU-18.

Las variables nuevas de `.env.example` pertenecen solo al backend. No se modificó `.env`. Faltan endpoint/deployment/clave/límites efectivos y autorización de consumo. La API v1 compatible no cambia el modelo de la tesis por GPT. Límites conservadores: 12 000 caracteres, 24 000 bytes de mensajes, 512 tokens de salida, timeout 30 s, dos solicitudes activas y diez diarias. Se rechaza sin truncar lo que excede el presupuesto. Confirmar cuotas, costos y límites reales antes de habilitar Foundry.

```powershell
.\.venv\Scripts\python.exe scripts/run-auth-e2e.py --inference
.\.venv\Scripts\python.exe scripts/run-inference-demo.py
# Otra terminal, solo con la demo iniciada:
.\.venv\Scripts\python.exe scripts/verify-hu12-demo.py
# Verificación sin llamadas cloud:
.\.venv\Scripts\python.exe scripts/verify-hu12-cloud.py
```

La demo utiliza 5176/18084 y un esquema propio; mismas claves locales en usuarios de prueba independientes. `HU12_SLOW` dentro de un texto ficticio permite observar RUNNING y respuesta controlada; `HU12_FAIL` produce fallo controlado. No usar esos marcadores en producción. Ctrl+C detiene/limpia solo recursos de esa demo. No iniciar otra instancia mientras esos puertos estén ocupados. El verificador de demo deja tres casos de respuesta/fallo/pendiente y URLs públicas sin credenciales en `docs/evidencias/hu12-demo-verification.json`.

La batería actual es **586 pruebas aprobadas**, con la integración auténtica Foundry registrada aparte como **NO EJECUTADA**. Ejecutar `verify-hu12-delivery.py` después de la regresión completa documentada. Los verificadores HU-07..11 corresponden a sus entregas históricas y conteos anteriores; para la entrega vigente usar HU-12. Las comparaciones de conservación HU-12 requieren las firmas previas privadas de este equipo. En esa entrega histórica HU-13 seguía pendiente; el estado vigente se documenta en la sección HU-13.


## Entrega historica HU-13: normalización y demo vigente

Revisiones aditivas `0007_normalized_result` y `0008_indicator_order`. La respuesta técnica original se conserva separada de los campos estructurados e indicadores relacionados. Normalización automática tras una nueva respuesta completa de HU-12; `POST /api/v1/analyses/{id}/normalize` valida una respuesta ya guardada sin otra inferencia. `GET .../normalized-result` solo devuelve un resultado VALID confirmado. Doble clic/concurrencia son idempotentes; la salida válida es inmutable.

Estados locales NOT_STARTED/VALID/INVALID/ERROR separados de RESPONSE_RECEIVED y fallos externos. Score inválido, prioridad desconocida o JSON mal formado no se reparan ni se presentan como resultado válido. HU-13 aportó la consulta técnica de `/resultado?analisis=...`. HU-14 la amplía con prioridad recomendada y conserva el JSON en un desplegable. HU-15 incorpora ahora la presentación funcional del número; ningún nivel o puntaje acredita veracidad factual.

```powershell
.\.venv\Scripts\python.exe scripts/run-normalization-demo.py
# Otra terminal, con la demo activa:
.\.venv\Scripts\python.exe scripts/verify-hu13-demo.py
.\.venv\Scripts\python.exe scripts/run-auth-e2e.py --normalization
.\.venv\Scripts\python.exe -m pytest -c backend/pyproject.toml backend/tests/test_normalization.py -q --tb=short
```

La demo usa 5176/18084; no iniciar un segundo runner en esos puertos. Reutiliza el esquema anterior y conserva datos/objetos al detenerse con Ctrl+C. En otro equipo sin manifiesto previo crea un esquema de prueba independiente y las cuatro cuentas locales de demostración; no cambia usuarios principales. El manifiesto local permite conservarla entre reinicios. No ejecutar el antiguo runner HU-12 para reemplazar una demo ya activa.

Marcadores de respuestas ficticias del proveedor: HU13_HIGH, HU13_MEDIUM, HU13_LOW, HU13_EMPTY, HU13_SCORE_BAD, HU13_PRIORITY_BAD, HU13_MISSING, HU13_NOT_JSON, HU13_TYPES y HU13_MALICIOUS. Son exclusivamente fixtures del proveedor controlado; no afectan el adaptador de producción. Las diez URLs preparadas están en `docs/evidencias/hu13-demo-verification.json`.

Batería histórica al cierre de HU-13: **708 aprobadas** (457 backend, 115 frontend, 136 Chromium). `verify-hu13-delivery.py` conserva ese conteo; para la entrega actual usar `verify-hu15-delivery.py` tras completar la regresión. Las firmas previas de conservación solo existen en este equipo. HU-12 permanece PARCIAL por Foundry auténtico no verificado; HU-09 por Azure Blob cloud; HU-06 por Bandeja/Historial y acciones futuras. Ninguna de esas dependencias se cierra con validación JSON. La entrega original HU-13 no incluyó HU-14/HU-15; la ampliación HU-14 actual se documenta a continuación y HU-15 se implementa en el incremento actual, sin avanzar a HU-16.

## Demostración y verificación HU-14

Batería histórica al cierre de HU-14: **762 aprobadas** —479 backend, 132 frontend y 151 Chromium—; 30 capturas en cinco anchos. Cuatro criterios y tres escenarios originales verificados. No se suman dos veces los subconjuntos HU-14.

Reutilizar primero los servicios activos. Si la demo 5176/18084 está detenida, desde otra terminal:

```powershell
.\.venv\Scripts\python.exe scripts/run-normalization-demo.py
```

El runner conserva el esquema y los objetos al detenerlo con Ctrl+C. No regenera cuentas ni contraseñas. Con la demo activa:

```powershell
.\.venv\Scripts\python.exe scripts/verify-hu14-demo.py
.\.venv\Scripts\python.exe -m pytest -c backend/pyproject.toml backend/tests/test_priority.py -q
.\.venv\Scripts\python.exe scripts/run-auth-e2e.py --priority
```

El primer comando prepara/recupera Alta, Media, Baja, pendiente e inválido mediante API y proveedor HTTP controlado, y escribe sus códigos/URLs en `docs/evidencias/hu14-demo-verification.json`. Bandeja sigue siendo una consulta exacta individual: abrir su fila → detalle → Resultado; recargar conserva el mismo nivel. Las comprobaciones de preservación de esta instalación usan firmas privadas capturadas antes de los cambios en `.local`; nunca reconstruyen una línea base después para afirmar preservación histórica.

## Demostración y verificación HU-15

Batería actual: **838 aprobadas** —508 backend, 159 frontend y 171 Chromium—; 30 capturas nuevas en cinco anchos. Bloque HU-01..15: **12 completas y tres parciales**, sin afirmar 15/15 ni implementar HU-16.

Con la demo ya preparada de HU-14 activa, consultar sin consumir nuevas solicitudes del proveedor:

```powershell
.\.venv\Scripts\python.exe scripts/verify-hu15-demo.py
.\.venv\Scripts\python.exe -m pytest -c backend/pyproject.toml backend/tests/test_score.py -q
.\.venv\Scripts\python.exe scripts/run-auth-e2e.py --score
```

El primer comando solo usa GET y login/logout en los cinco casos existentes: Alta/83, Media/50, Baja/0, pendiente e inválido. Sus códigos/URLs están en `docs/evidencias/hu15-demo-verification.json`. Los extremos, score 75 y combinaciones HIGH/0/LOW/100 se crean únicamente como fixtures de pruebas aisladas. No editar casos válidos ni contadores de consumo. `verify-hu15-delivery.py` consolida la batería actual; los verificadores HU-13/HU-14 mantienen sus conteos históricos.


## Verificación histórica después de Foundry real

Los conteos y verificadores por entrega anteriores son históricos. El cierre vigente está en [CIERRE_HU12_FOUNDRY_REAL.md](docs/CIERRE_HU12_FOUNDRY_REAL.md). La regresión aísla Foundry real antes de cargar configuración y emplea proveedor HTTP controlado; pytest, Chromium y build no consumen Azure. El presupuesto persistente local está agotado y no se reinicia por reinicio o cambio de fecha. No borrar `.local/foundry-real-budget.json`.

```powershell
.\.venv\Scripts\python.exe scripts/verify-foundry-preservation.py
.\.venv\Scripts\python.exe scripts/verify-foundry-historical.py
.\.venv\Scripts\python.exe scripts/verify-foundry-demo.py
.\.venv\Scripts\python.exe scripts/verify-foundry-delivery.py
```

Son verificadores de solo lectura de resultados, con login/logout y firmas privadas previas de esta instalación. Mantienen 15 casos originales, ocho objetos, cuatro cuentas y 18 casos demo; la principal contiene ahora 16 casos. Las 227 evidencias raíz originales de HU-15 están archivadas en `docs/evidencias/baseline-hu15`. No regenerar cuentas ni cambiar Azure Blob. El prompt v1 sigue intacto; una propuesta v2 se documenta sin aplicarla ni invocarla. No se avanza a HU-16.


## Verificación vigente: cierre integral HU-01 a HU-15

```powershell
.\.venv\Scripts\python.exe scripts/verify-integral-preservation.py
.\.venv\Scripts\python.exe scripts/verify-foundry-historical.py
.\.venv\Scripts\python.exe scripts/verify-foundry-demo.py
.\.venv\Scripts\python.exe scripts/verify-integral-ui.py
.\.venv\Scripts\python.exe scripts/verify-integral-delivery.py
```

Para las nuevas tablas en Chromium aislado: `scripts/run-auth-e2e.py --collections` (secuencial respecto a los otros runners). No invoca Azure. No borrar el ledger anterior ni activar una nueva campana sin aprobacion adicional. Blob cloud requiere un recurso que aun no existe: [configuracion preparada](docs/AZURE_BLOB_HU09_PREPARADO.md). La plantilla no se despliega automaticamente ni modifica la principal/Azurite. El informe integral contiene matrices, comandos y guion completo del profesor.
