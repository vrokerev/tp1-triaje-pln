# TP1 ISW · Fundamentos y persistencia

Implementación de HU-01, HU-02 y HU-03. React/Vite/TypeScript, FastAPI/Python, SQLAlchemy/Alembic y PostgreSQL real. Incluye login y cierre de sesión con permisos por rol. No incluye administración de usuarios, jerarquías, registro de casos ni PLN. El diagnóstico frontend → API → PostgreSQL se conserva en `/estado`. Véase la [entrega de HU-03](docs/ENTREGA_HU03.md).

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
```

`setup-local.ps1` genera `.env` privado con secretos aleatorios exclusivamente locales y `frontend/.env` con URL pública de API. Conserva archivos existentes; no imprime secretos. `.env.example` y `frontend/.env.example` son plantillas sin credenciales reales. No copiar secretos a Git, frontend, capturas o informes. No borrar/regenerar `.env` si ya existe un volumen PostgreSQL: la contraseña inicial del volumen no cambia por editar la variable.

PostgreSQL escucha solo en `127.0.0.1:55432`; Azurite Blob solo en `127.0.0.1:10000`. Son servicios locales con volúmenes persistentes de Compose. Azurite emula la API de objetos, no es Azure cloud. Solo se utiliza para probar HU-02 CA03/E3; no hay una función de subida de archivos de HU-09.

## Iniciar y detener

Terminal 1, backend:

```powershell
Set-Location 'C:\Users\PC\Desktop\TESIS APLICACION'
.\.venv\Scripts\python.exe -m uvicorn app.main:create_app --factory --app-dir backend --host 127.0.0.1 --port 18080 --reload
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

Pruebas HU-03 de navegador en esquema PostgreSQL y servidores temporales propios (puertos 18081/5174, sin tocar los datos de aplicación):

```powershell
.\.venv\Scripts\python.exe .\scripts\run-auth-e2e.py
```

El runner genera claves aleatorias solo en memoria, migra un esquema aislado, prueba los tres roles y elimina exclusivamente sus recursos de prueba. No guarda claves, cookies, traces o videos. Las capturas se toman sin contraseña y el XML se sanitiza. Requiere haber instalado Chromium con `scripts/e2e.ps1 -InstallBrowser`. Los servidores temporales se terminan al finalizar; los servicios principales siguen funcionando.

## HU-03 y cuentas locales de demostración

El sistema valida credenciales en PostgreSQL. Usa Argon2id y cookie HttpOnly con identificador aleatorio; guarda solo SHA-256 del identificador de sesión. La cookie vence en 60 minutos y el logout revoca el registro en BD. No se guardan tokens en localStorage/sessionStorage. Solo `/health`, `/health/ready` y los recursos estáticos de la SPA son públicos; los endpoints de identidad y de cada área requieren sesión válida.

Tres cuentas identificadas como **datos de prueba**:

| Rol | Correo |
|---|---|
| Verificador | demo.verificador@tp1.invalid |
| Supervisor/Editor | demo.editor@tp1.invalid |
| Administrador | demo.admin@tp1.invalid |

Prepararlas de forma interactiva, con contraseñas propias de demostración (12–128 caracteres), ingresadas sin eco:

```powershell
.\.venv\Scripts\python.exe -m app.demo_accounts
```

Es idempotente: si ya existen marcadas como demo y con el rol esperado, las conserva y no pide ni modifica claves. Si hay una cuenta no-demo en uno de esos correos, aborta toda la operación. No expone registro público ni permite crear otros usuarios.

Para restablecer **explícitamente** sus contraseñas y revocar las sesiones de esas cuentas:

```powershell
.\.venv\Scripts\python.exe -m app.demo_accounts --reset
```

Se solicitan y confirman las tres claves mediante entrada oculta; no se imprimen ni se guardan en archivos. No cambia roles, jerarquías ni el estado activo de cuentas existentes. No use contraseñas personales o de otros servicios.

En esta entrega las tres cuentas ya fueron creadas con claves aleatorias no impresas ni conservadas. **Antes de la primera demostración humana, use `--reset` para definir sus claves.** No hay una contraseña por defecto que pueda recuperarse del repositorio. La opción `--random` sirve para preparar cuentas sin claves conocidas; conserva las existentes y no sustituye el paso interactivo para usarlas.

Demostración: abrir `/ingresar`, probar campos vacíos y credenciales incorrectas; ingresar con cada rol y verificar su destino; recargar, intentar URL de otro rol, cerrar sesión y abrir de nuevo una URL protegida. Los destinos son áreas mínimas de acceso autorizado; no implementan HU-04/05 ni las funciones de revisión posteriores.

## Configuración de sesión y futuro despliegue

Variables no secretas opcionales: `ENVIRONMENT=development`, `SESSION_COOKIE_SECURE=false`, `SESSION_COOKIE_SAMESITE=strict`, `SESSION_TTL_MINUTES=60`. En producción debe usarse `ENVIRONMENT=production`, `SESSION_COOKIE_SECURE=true`, HTTPS y CORS_ORIGINS concretos. El backend rechaza configuración productiva sin cookie Secure. No requiere clave JWT porque la sesión es opaca y se valida en PostgreSQL.

Se recomienda alojar frontend y API bajo el mismo sitio mediante dominio propio o proxy `/api`. Si se usan sitios diferentes, `SESSION_COOKIE_SAMESITE=none` requiere Secure y sigue vigente la validación estricta de Origin para POST; las políticas de bloqueo de cookies de terceros de algunos navegadores hacen preferible mismo sitio. No hay dependencia de memoria del servidor para conservar sesiones, por lo que el almacenamiento compartido sirve para varias instancias Azure.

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
backend/app/main.py           composición FastAPI y dos rutas de salud
backend/migrations/           migración Alembic estática y versionada
backend/tests/                configuración/API, PostgreSQL y objetos
tests/e2e/                    recorrido real de frontend a BD
scripts/                      configuración y herramientas locales
docs/                         análisis, decisiones y evidencia
compose.yaml                  PostgreSQL y Azurite locales
.gitignore                    excluye secretos, dependencias y datos locales
```

Los modelos preparan relaciones futuras sin implementar sus funcionalidades. HU-03 añade hashing, sesiones y permisos por rol; permisos por equipo/caso, extracción, asignación editorial, revisión inmutable y Foundry siguen pendientes de sus HU autorizadas. La migración 0002 añade auth_sessions y users.is_demo, sin eliminar datos ni reescribir contraseñas existentes.

Evidencia de conectividad y conservación de fuentes, con los servidores iniciados:

```powershell
.\.venv\Scripts\python.exe .\scripts\verify-foundation.py
```

## Git y cambios

Repositorio local preparado con `git init -b main`. Verificar `git status --short` y `git check-ignore .env frontend/.env .venv .tools .local`. No se creó un remoto ni se publicó nada. Contexto conserva sus bytes originales; se incluye como documentación fuente del proyecto. Los commits deben seleccionar archivos sin secretos y respetar el alcance aprobado. La versión ejecutada y resultados están en [el informe de entrega](docs/ENTREGA_HU01_HU02.md).
