# TP1 ISW · Fundamentos y persistencia

Implementación autorizada exclusivamente de HU-01 y HU-02. React/Vite/TypeScript, FastAPI/Python, SQLAlchemy/Alembic y PostgreSQL real. No incluye login, registro de casos, IA ni endpoints de negocio de HU-03 en adelante. El frontend permite comprobar la conexión real frontend → API → PostgreSQL migrado; no simula resultados periodísticos.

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

El test E2E ejecuta escritorio y móvil contra API/BD reales, sin interceptar ni simular respuestas. Las tres pruebas unitarias de React usan dobles HTTP únicamente para verificar mensajes de estado; no son la evidencia de conectividad.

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

Los modelos preparan relaciones futuras sin implementar historias posteriores. Las reglas de autorización por rol/equipo, hashing de cuentas usables, extracción, asignación editorial, revisión inmutable y comunicación con Foundry se construirán en sus HU autorizadas; tener columnas o CHECK no las declara implementadas.

Evidencia de conectividad y conservación de fuentes, con los servidores iniciados:

```powershell
.\.venv\Scripts\python.exe .\scripts\verify-foundation.py
```

## Git y cambios

Repositorio local preparado con `git init -b main`. Verificar `git status --short` y `git check-ignore .env frontend/.env .venv .tools .local`. No se creó un remoto ni se publicó nada. Contexto conserva sus bytes originales; se incluye como documentación fuente del proyecto. Los commits deben seleccionar archivos sin secretos y respetar el alcance aprobado. La versión ejecutada y resultados están en [el informe de entrega](docs/ENTREGA_HU01_HU02.md).
