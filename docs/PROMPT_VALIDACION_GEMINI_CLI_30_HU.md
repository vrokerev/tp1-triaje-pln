# Prompt de Auditoría y Validación Integral — 30 HUs (TP1 Grupo 5)

Actúa como auditor técnico y QA senior. Tu objetivo es verificar **uno por uno** los criterios de aceptación (CA) y escenarios Gherkin de las **30 Historias de Usuario (HU-01 a HU-30)** del proyecto `TP1 | Detección de desinformación con PLN` en el repositorio local y contra el entorno desplegado.

## 1. Entorno Desplegado (Producción)
- **Frontend (Vercel)**: `https://tp1-triaje-pln.vercel.app/`
- **Backend (Render)**: `https://tp1-triaje-pln.onrender.com`
- **Health Checks**:
  - `GET https://tp1-triaje-pln.onrender.com/health`
  - `GET https://tp1-triaje-pln.onrender.com/health/ready`
- **Base de datos**: Supabase (PostgreSQL)
- **Almacenamiento**: Azure Blob Storage (`tp1triajeuploads`, contenedor `tp1-uploads`)
- **IA**: Microsoft Foundry (`Phi-4-mini-instruct`, prompt `tp1-triage-v8`, normalizador `tp1-triage-normalization-v4`)

### Cuentas de prueba en Producción
- **Verificador**: `verificador@tp1.pe` / `Tp1Demo2026!`
- **Supervisor**: `supervisor@tp1.pe` / `Tp1Demo2026!`
- **Administrador**: `admin@tp1.pe` / `Tp1Demo2026!`

---

## 2. Instrucciones para la Validación
1. **No des por aprobada ninguna HU** solo porque exista el archivo o pantalla.
2. Verifica cada flujo **end-to-end** (UI + API + persistencia en PostgreSQL).
3. Para cada fallo encontrado:
   - Documenta el error exacto (endpoint, status HTTP, payload, captura o log).
   - Corrige el defecto en el código si aplica, ejecuta pruebas de regresión y vuelve a validar.
4. No inventes resultados ni marques como aprobado lo que no ejecutaste.

---

## 3. Listado de las 30 HU a Validar

### Sprint 1 (HU-01 a HU-10)
- **HU-01 · Estructura inicial del proyecto**: Separación `frontend/`, `backend/`, `docs/`, guía en `README.md`, `.env.example` sin secretos, `/health` y `/health/ready` respondiendo `200`.
- **HU-02 · Persistencia relacional del sistema**: Migraciones Alembic `0001`..`0009`, PK/FK, integridad referencial, referencias a Blob sin binarios en PostgreSQL.
- **HU-03 · Inicio de sesión por roles**: Login con los 3 roles, cookie `HttpOnly`, error genérico en credenciales inválidas, bloqueo de rutas sin sesión.
- **HU-04 · Administración de usuarios y roles**: `/administracion` como `admin@tp1.pe`, listado de usuarios, cambio de rol validado en backend, rechazo a no-admin (`403`).
- **HU-05 · Relación supervisor–verificador**: Asignar/reasignar supervisor a verificador sin perder análisis previos; rechazo si el destino no es `SUPERVISOR`.
- **HU-06 · Interfaz web adaptable**: Verificar las 8 vistas (Inicio, Bandeja, Nuevo análisis, Procesamiento, Resultado, Historial, Supervisión, Administración) en `1280px` y `390px` sin desbordamiento.
- **HU-07 · Ingreso de contenido textual**: Validación de texto vacío/espacios, asociación al usuario, confirmación e idempotencia ante doble clic.
- **HU-08 · Registro de enlaces como fuente**: Validación HTTP/HTTPS, rechazo de URLs inválidas/SSRF, extracción de texto legible (limpiando `header`, `nav`, `footer`, `aside`, `svg`), auto-relleno cuando el campo está vacío y fallback manual.
- **HU-09 · Adjuntos documentales e imágenes**: Subida de PDF, DOCX, JPG, PNG a Azure Blob Storage (`tp1-uploads`), registro de metadatos/hash en PostgreSQL, rechazo de formatos/tamaños no permitidos, extracción/OCR sin inventar texto.
- **HU-10 · Registro de contexto del contenido**: Campos origen, autor, canal y motivo; soporte de contexto parcial y visualización en detalle.

### Sprint 2 (HU-11 a HU-20)
- **HU-11 · Identificación única de análisis**: UUID + código `AN-0000000000XX` + fecha/hora automática; inmutable en reintentos.
- **HU-12 · Integración de PLN mediante backend**: `FoundryAdapter` en backend, credenciales nunca expuestas al navegador, registro de modelo y versión de prompt.
- **HU-13 · Normalización de respuesta del PLN**: Solo `LOW`/`MEDIUM`/`HIGH` en español, score entero `0..100`, indicadores con evidencia literal, explicación terminada en `"Requiere revisión humana."`, rechazo recuperable si es inválido.
- **HU-14 · Presentación de prioridad del caso**: Alta/Media/Baja coherente entre Bandeja y Resultado, aclarando que es prioridad de revisión y no veredicto.
- **HU-15 · Visualización de score de priorización**: `N de 100` desde DB, aclarando que no es probabilidad de falsedad; ausente si es inválido/pendiente.
- **HU-16 · Indicadores y explicación del análisis**: Tipo, severidad, evidencia textual literal y explicación; manejo limpio cuando `indicators=[]`.
- **HU-17 · Estados de procesamiento del análisis**: Transiciones `RECEIVED` → `REQUESTED` → `PERSISTED` (o `PENDING`/`FAILED`).
- **HU-18 · Recuperación de errores y reintentos**: Mensajes claros ante fallos/timeout, conservación de contenido e ID, reintento sin duplicar casos.
- **HU-19 · Bandeja priorizada con contadores**: Contadores reales de Alta, Media y Baja sobre casos autorizados y validados.
- **HU-20 · Búsqueda, filtros y orden de la bandeja**: Búsqueda por código/término, filtros por prioridad y estado, orden asc/desc desde encabezados de columna, estado vacío y *Restablecer filtros*.

### Sprint 3 (HU-21 a HU-30)
- **HU-21 · Consulta del resultado automático original**: Inmutabilidad del resultado de IA tras revisiones humanas.
- **HU-22 · Decisión humana sobre la recomendación**: Acciones Confirmar, Ajustar (con justificación obligatoria) y Descartar, con autor y fecha/hora.
- **HU-23 · Corrección de explicación automática**: Marcar como adecuada o registrar corrección sin sobrescribir la original.
- **HU-24 · Feedback sucesivo y respuestas del supervisor**: Múltiples feedbacks por análisis + respuesta enlazada del supervisor.
- **HU-25 · Historial de revisiones y modificaciones**: Cronología completa de decisiones, correcciones, feedbacks y asignaciones en `/historial`.
- **HU-26 · Asignación y reasignación de análisis**: Supervisor asigna y reasigna casos a verificadores de su equipo; rechazo horizontal fuera de equipo.
- **HU-27 · Panel operativo de supervisión**: Categorías *Sin asignar*, *En revisión* y *Observados* con contadores reales.
- **HU-28 · Registro de auditoría de acciones**: Eventos de login, decisiones y asignaciones sin secretos, solo accesible para `ADMIN`.
- **HU-29 · Métricas operativas y estado de usuarios**: Contadores reales desde PostgreSQL en `/administracion`, solo accesible para `ADMIN`.
- **HU-30 · Validación del flujo con usuario final**: Verificar que existen los instrumentos en `docs/validacion/` (protocolo, consentimiento informado, guion de tareas, plantillas). Marcar sesiones reales con periodistas como **pendiente externo**.
