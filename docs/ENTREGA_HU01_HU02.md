# Entrega técnica de HU-01 y HU-02

Fecha local: 3 de noviembre de 2026, America/Bogota. Directorio: C:\Users\PC\Desktop\TESIS APLICACION. Alcance autorizado: estructura inicial y persistencia relacional. No se implementó HU-03 ni se avanzó automáticamente a otras historias.

**Resultado: HU-01 y HU-02 cumplen sus cuatro criterios y tres escenarios cada una en el entorno local documentado.** PostgreSQL real ejecuta la migración y las pruebas de integridad; Azurite conserva bytes reales bajo la API local de objetos. La emulación se declara explícitamente y no equivale a Azure cloud ni a completar HU-09.

## Estructura y archivos

```text
TESIS APLICACION/
├── Contexto/                           originales intactos
├── frontend/
│   ├── src/{App.tsx,api.ts,main.tsx,styles.css}
│   ├── tests/{App.test.tsx,config.test.ts,setup.ts}
│   ├── .env.example
│   ├── index.html
│   ├── package.json / package-lock.json
│   ├── tsconfig.json
│   └── vite.config.ts
├── backend/
│   ├── app/{main.py,database.py,models.py}
│   ├── app/core/config.py
│   ├── app/__init__.py / core/__init__.py
│   ├── migrations/env.py / script.py.mako
│   ├── migrations/versions/0001_initial_schema_initial_relational_schema_hu_02.py
│   ├── tests/{conftest.py,test_foundation.py,test_persistence.py,test_object_reference.py}
│   ├── alembic.ini
│   ├── pyproject.toml
│   └── requirements.lock
├── tests/{playwright.config.ts,e2e/foundation.spec.ts}
├── scripts/{setup-local.ps1,setup-node.ps1,frontend.ps1,e2e.ps1,verify-foundation.py}
├── docs/                               análisis, aceptación y evidencias
├── compose.yaml
├── .env.example / .gitignore / .gitattributes
└── README.md
```

`.venv`, `.tools`, `.local`, `.env`, `frontend/.env`, node_modules y builds son artefactos privados/locales ignorados. Git local está inicializado en main; no hay remoto ni publicación. No se creó commit atribuido a los estudiantes sin configurar su identidad.

| Archivo/grupo | Responsabilidad |
|---|---|
| frontend/package.json, lock y configuración Vite/TS | Dependencias fijadas, arranque, compilación y pruebas |
| frontend/src/App.tsx, api.ts, estilos y entrypoints | Única pantalla de base técnica y consulta real de salud; sin login ni datos editoriales ficticios |
| frontend/tests | Tres pruebas de estado UI con dobles HTTP declarados y una prueba real del fallo de configuración de build |
| backend/app/core/config.py | DATABASE_URL obligatoria, validación y errores sin revelar valores; .env raíz independiente del cwd |
| backend/app/database.py | Metadata con nombres de restricciones y motor PostgreSQL con parámetros ocultos |
| backend/app/models.py | Ocho entidades, PK/FK, dominios, unicidad, checks y timestamps con zona |
| backend/app/main.py | Composición FastAPI, CORS local, /health y /health/ready; no CRUD de negocio |
| backend/migrations y alembic.ini | Migración inicial estática versionada, aplicación a entorno limpio y detección de drift |
| backend/tests/conftest.py | Esquema aleatorio aislado, migración real y limpieza exclusiva de datos de prueba |
| backend/tests/test_foundation.py | Arranque API, configuración incompleta sin secretos y separación del repositorio |
| backend/tests/test_persistence.py | Commit/reconexión, relaciones, FK inválidas, unicidad, score, estado y esquema sin binarios |
| backend/tests/test_object_reference.py | Subida/descarga real en Azurite, tamaño y referencia persistida en PostgreSQL |
| compose.yaml | PostgreSQL 17 y Azurite en loopback, volúmenes persistentes, healthcheck PostgreSQL |
| scripts/setup-local.ps1 | Generación idempotente de secretos locales aleatorios sin imprimirlos |
| scripts/setup-node.ps1 / frontend.ps1 | Node portable verificado y npm con PATH temporal del proceso |
| scripts/e2e.ps1 y tests/e2e | Chromium local y navegador contra servicios reales en escritorio/móvil; captura evidencia |
| scripts/verify-foundation.py | Informe JSON de endpoints, versiones, tablas y hashes; no crea casos ni imprime secretos |
| README.md | Instalación, inicio/parada, pruebas y alternativa sin Docker |

## Tecnologías y versiones verificadas

| Componente | Versión |
|---|---|
| Python | 3.12.4 |
| Node portable del proyecto | 24.22.1 |
| React / React DOM | 19.3.1 |
| Vite / TypeScript | 8.3.5 / 5.9.3 |
| FastAPI / Uvicorn | 0.162.0 / 0.54.0 |
| SQLAlchemy / Alembic | 2.1.8 / 1.20.1 |
| psycopg / Pydantic / pydantic-settings | 3.3.7 / 2.14.2 / 2.16.2 |
| PostgreSQL | 17.11, imagen bookworm |
| Azurite | 3.37.0, API Blob 2026-06-06 seleccionada en test |
| SDK Azure Blob | 12.31.1, exclusivamente herramienta de prueba de objetos |
| pytest / Vitest / Playwright | 9.2.0 / 4.1.12 / 1.56.1 |
| Docker Engine / Compose / Git instalados | 28.1.1 / 2.35.1-desktop.1 / 2.45.2.windows.1 |

Dependencias transitivas Python en requirements.lock y frontend en package-lock.json. Node global 20.17.0 quedó intacto; el proyecto utiliza su distribución portable local para soportar dependencias actuales corregidas. Las versiones proceden de instalación y ejecución efectivas, no de una suposición del informe previo.

Imágenes descargadas y ejecutadas:

- PostgreSQL: sha256:839fbb5a4942a7758dd93e18b42ea5649807491a0545b5eeeb8f0b8bb11857a5.
- Azurite: sha256:830430c1da1a2d537e08f3e6764dd1f5ae00cf0346bcaf625b968ec3f0971fd5.

## Inicio en Windows

Instalación completa y alternativa nativa en [README](../README.md). Desde la raíz, con Docker Desktop abierto:

```powershell
Set-Location 'C:\Users\PC\Desktop\TESIS APLICACION'
docker compose up -d --wait
.\.venv\Scripts\python.exe -m alembic -c .\backend\alembic.ini upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:create_app --factory --app-dir backend --host 127.0.0.1 --port 18080 --reload
```

Otra terminal:

```powershell
Set-Location 'C:\Users\PC\Desktop\TESIS APLICACION'
.\scripts\frontend.ps1 dev
```

Frontend [127.0.0.1:5173](http://127.0.0.1:5173), API [127.0.0.1:18080/health](http://127.0.0.1:18080/health), conexión [health/ready](http://127.0.0.1:18080/health/ready). PostgreSQL en 127.0.0.1:55432. Detener procesos con Ctrl+C; `docker compose stop` conserva volúmenes y datos. No se ejecutó eliminación de volúmenes.

## Resultados y evidencia técnica

| Comprobación ejecutada | Resultado |
|---|---|
| docker compose up -d --wait | PostgreSQL healthy; Azurite iniciado |
| alembic upgrade head | Aplicada 0001_initial_schema en PostgreSQL real |
| alembic current / check | 0001_initial_schema (head); sin nuevas operaciones respecto a modelos |
| pytest backend | 15 pasaron; sin fallos ni omitidos |
| Vitest frontend | 4 pasaron; sin fallos |
| Playwright real | 2 pasaron, desktop 1280 y mobile 390; sin errores JavaScript observados ni desborde horizontal |
| tsc -b y vite build | Compilación correcta |
| Ruff / compileall / pip check | Sin errores; dependencias Python consistentes |
| npm audit | Cero vulnerabilidades reportadas al cierre |
| npm ci --dry-run --ignore-scripts | Lockfile consistente, sin cambios necesarios |
| GET /health | HTTP 200, status ok |
| GET /health/ready | HTTP 200, database connected, schema current |
| GET frontend | HTTP 200; React muestra entorno conectado consultando API real |
| Hashes Contexto | 18/18 archivos idénticos a antes de implementación |

Los tests aplican la migración a otro esquema nuevo de la misma PostgreSQL real, realizan INSERT y COMMIT y descartan el pool antes de leer con otra conexión. No se valida persistencia mediante objetos que solo existen en memoria. E1 guarda usuario de prueba desactivado, contenido, análisis e indicador relacionados y también relaciones de asignación/feedback/respuesta/auditoría. E2 obtiene SQLSTATE 23503 al intentar FK de análisis inexistente. E3 sube un PNG válido de 68 bytes a Azurite, lo descarga byte por byte, confirma tamaño y consulta la referencia/metadatos en PostgreSQL tras commit/reconexión. No hay columnas BYTEA en el esquema.

Los datos controlados se identifican con TEST/example.invalid y se eliminan junto con su esquema y contenedor de prueba. No se dejan cuentas utilizables, contraseñas de demostración ni noticias inventadas en la aplicación. La BD de aplicación queda migrada y sin casos de negocio creados por el sistema. No se afirma carga de usuarios/registro/análisis editorial como funcionalidad disponible.

Evidencias conservadas:

- [Verificación real de versiones, servicios y estructura](evidencias/verificacion-servicios.json).
- [JUnit backend, incluyendo stdout de commit/reconexión y objeto](evidencias/backend-tests.xml).
- [JUnit frontend](evidencias/frontend-tests.xml).
- [JUnit E2E](evidencias/e2e-tests.xml).
- [Captura escritorio](evidencias/frontend-1280.png) y [captura móvil](evidencias/frontend-390.png).
- [Baseline SHA-256 de Contexto](evidencias/contexto-original.sha256.json).
- [Informe completo de npm audit](evidencias/npm-audit.json).
- [Aceptación individual y originales HU-01/HU-02](ACEPTACION_HU01_HU02.md).

Regenerar evidencia de servicios con `.\.venv\Scripts\python.exe .\scripts\verify-foundation.py`, con ambos servidores y PostgreSQL encendidos. JUnit puede contener paths del equipo y datos de prueba identificados; no contiene valores privados de .env.

## Decisiones sencillas y diferencias físicas respecto al diseño

Se conservaron las ocho entidades y relaciones del gráfico vigente. Dominios internos VERIFIER/SUPERVISOR/ADMIN corresponden a los tres roles documentales; no se implementa todavía acceso. request_status y review_status son campos separados. No se crean usuarios iniciales usables, generador de código de negocio, flujo de revisión ni envío PLN.

El campo context genérico se concretó en cuatro columnas opcionales: context_origin, context_author, context_channel y context_reason. Se añadieron texto extraído, nombre/tamaño/estado de extracción, contador de intentos y último código de error para evitar pérdida de información futura. storage_uri es una referencia estable, sin tokens/SAS. UUID se genera como identidad técnica SQLAlchemy; la identificación de negocio HU-11 queda pendiente. Las restricciones de dominios de severidad/estados/decisión son precisiones iniciales que deberán revisarse al aprobar sus contratos; COMMENT permite feedback sin decisión editorial.

Los DELETE referenciados usan RESTRICT para conservar integridad. Índice parcial permite una sola asignación vigente y versión de feedback única por análisis. Estas restricciones no sustituyen autorización por equipo, comprobación de rol de supervisor, idempotencia de endpoints o inmutabilidad de decisiones humanas: son funcionalidades posteriores, no se declaran completadas.

## Dificultades y riesgos residuales

- El inicio de Docker Desktop desde la sesión fue rechazado por revisión automática de permisos; el usuario lo abrió manualmente. No se cambió configuración Windows.
- El puerto 8000 no pudo enlazarse por permisos/reserva del sistema. Se usó 18080, sin modificar firewall ni rangos de puertos.
- El Node global era antiguo para herramientas actuales. Se resolvió con Node portable local y SHA-256 oficial; no actualización global.
- La selección inicial de pruebas frontend tenía avisos de seguridad. Se sustituyó por versiones corregidas y el audit final indica cero; no se aplicó un upgrade forzado sin revisar compatibilidad.
- SDK Blob y Azurite diferían en versión API. El test solicita 2026-06-06 compatible, sin desactivar comprobaciones del emulador.
- pytest conserva un aviso de deprecación del TestClient de Starlette respecto a httpx; no es un fallo. Revisar la migración recomendada de esa herramienta de pruebas al mantener dependencias. Playwright puede mostrar aviso de variables de color del terminal, sin efecto funcional.
- La cuenta PostgreSQL de Compose es exclusivamente local y puede crear esquemas de test. Antes de producción deberá separarse el usuario de migración del runtime con privilegios mínimos. La API está expuesta solo a loopback.
- Alternativa PostgreSQL/Azurite nativos documentada, no ejecutada. Cloud Azure y los ocho prototipos móviles completos no forman parte de estas dos HU.

## Preparación para HU-03

Antes de autorizar su implementación, acordar cuentas iniciales, política de contraseña/hash Argon2id, duración y almacenamiento de sesión/token, permisos por rol y recurso y propagación de cambios de rol. Usar las relaciones existentes y añadir pruebas de acceso válido/incorrecto/inactivo, URL directa y operación sin sesión. No convertir los usuarios desactivados de integración en cuentas de demostración.

HU-03 permanece pendiente y sin implementar. Esta entrega se detiene en HU-02 para revisión del equipo.
