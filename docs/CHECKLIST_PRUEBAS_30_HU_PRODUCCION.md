# Checklist de Pruebas en Producción — 30 Historias de Usuario (TP1 Grupo 5)

- [ ] **Frontend (Vercel)**: https://tp1-triaje-pln.vercel.app/
- [ ] **Backend (Render)**: https://tp1-triaje-pln.onrender.com

## Cuentas de Prueba (Supabase)

| Rol                 | Correo                 | Contraseña      |
| ------------------- | ---------------------- | ---------------- |
| Verificador         | `verificador@tp1.pe` | `Tp1Demo2026!` |
| Supervisor / Editor | `supervisor@tp1.pe`  | `Tp1Demo2026!` |
| Administrador       | `admin@tp1.pe`       | `Tp1Demo2026!` |

---

## Checklist HU-01 a HU-30

### Sprint 1

- [X] **HU-01 · Estructura inicial del proyecto**: Abrir [Frontend](https://tp1-triaje-pln.vercel.app/), [Estado del entorno](https://tp1-triaje-pln.vercel.app/estado), [Backend /health](https://tp1-triaje-pln.onrender.com/health) y [Backend /health/ready](https://tp1-triaje-pln.onrender.com/health/ready) (debe devolver `{"status":"ready","database":"connected","schema":"current"}`).
- [X] **HU-02 · Persistencia relacional del sistema**: Comprobar que los registros creados sobreviven tras recargar la página o cerrar sesión.
- [X] **HU-03 · Inicio de sesión por roles**: Iniciar sesión con los 3 roles; probar contraseña incorrecta (mensaje genérico) y acceso sin sesión a `/bandeja` (redirige a login).
- [X] **HU-04 · Administración de usuarios y roles**: Entrar como `admin@tp1.pe` → `/administracion` → consultar usuarios y cambiar rol de prueba.
- [X] **HU-05 · Relación supervisor–verificador**: Como `admin@tp1.pe` → asignar `supervisor@tp1.pe` como supervisor de `verificador@tp1.pe`.
- [X] **HU-06 · Interfaz web adaptable**: Abrir Inicio, Bandeja, Nuevo análisis, Procesamiento, Resultado, Historial, Supervisión y Administración en escritorio y móvil (`390px`).
- [X] **HU-07 · Ingreso de contenido textual**: Como `verificador@tp1.pe` → `/nuevo-analisis` → enviar texto vacío (debe rechazar) y luego texto válido.
- [ ] **HU-08 · Registro de enlaces como fuente**: En `/nuevo-analisis` → probar URL inválida (rechaza) y URL válida `https://...` (conserva URL y permite texto manual si falla extracción).
- [ ] **HU-09 · Adjuntos documentales e imágenes**: En `/nuevo-analisis` → subir un PDF/DOCX/JPG/PNG válido (se guarda en Azure Blob `tp1-uploads`) y probar un formato inválido (rechaza).
- [ ] **HU-10 · Registro de contexto del contenido**: Completar origen, autor, canal y motivo (parcial o completo) y verificar que se muestra en el detalle.

### Sprint 2

- [ ] **HU-11 · Identificación única de análisis**: Confirmar que cada análisis recibe código `AN-0000000000XX` y fecha/hora automática.
- [ ] **HU-12 · Integración de PLN mediante backend**: Ejecutar análisis con Microsoft Foundry (`Phi-4-mini-instruct`) y verificar en DevTools que no hay API keys en el navegador.
- [ ] **HU-13 · Normalización de respuesta del PLN**: Verificar que el resultado muestra prioridad en español (`Alta`/`Media`/`Baja`), score `0..100` e indicadores.
- [ ] **HU-14 · Presentación de prioridad del caso**: Comprobar que la prioridad coincide entre Bandeja y Resultado, y aclara que es prioridad de revisión (no veredicto).
- [ ] **HU-15 · Visualización de score de priorización**: Comprobar `N de 100` y que aclara que no es porcentaje de falsedad.
- [ ] **HU-16 · Indicadores y explicación del análisis**: Verificar tipo, severidad, evidencia textual literal y explicación automática en `/resultado`.
- [ ] **HU-17 · Estados de procesamiento del análisis**: Observar las transiciones de estado (`RECEIVED` → `REQUESTED` → `PERSISTED` o `PENDING`/`FAILED`).
- [ ] **HU-18 · Recuperación de errores y reintentos**: Si un caso falla, verificar que conserva el contenido y permite reintentar sobre el mismo `AN-`.
- [ ] **HU-19 · Bandeja priorizada con contadores**: En `/bandeja`, verificar contadores reales de Alta, Media y Baja.
- [ ] **HU-20 · Búsqueda, filtros y orden de la bandeja**: Probar búsqueda por código/término, filtro por prioridad y estado, clic en encabezados para ordenar asc/desc, búsqueda sin resultados y *Restablecer filtros*.

### Sprint 3

- [ ] **HU-21 · Consulta del resultado automático original**: Verificar que el resultado original de la IA permanece intacto tras una revisión humana.
- [ ] **HU-22 · Decisión humana sobre la recomendación**: En `/resultado`, probar Confirmar, Ajustar (con justificación) y Descartar.
- [ ] **HU-23 · Corrección de explicación automática**: Marcar la explicación como adecuada o registrar una corrección sin borrar la original.
- [ ] **HU-24 · Feedback sucesivo y respuestas del supervisor**: Registrar 2 feedbacks como verificador y responder como `supervisor@tp1.pe`.
- [ ] **HU-25 · Historial de revisiones y modificaciones**: Abrir `/historial` y verificar que aparecen todas las acciones con usuario y fecha/hora.
- [ ] **HU-26 · Asignación y reasignación de análisis**: Como `supervisor@tp1.pe` → `/supervision` → asignar y reasignar un caso a `verificador@tp1.pe`.
- [ ] **HU-27 · Panel operativo de supervisión**: Verificar categorías *Sin asignar*, *En revisión* y *Observados* en `/supervision`.
- [ ] **HU-28 · Registro de auditoría de acciones**: Como `admin@tp1.pe` → consultar eventos de login, decisiones y asignaciones sin datos secretos.
- [ ] **HU-29 · Métricas operativas y estado de usuarios**: Como `admin@tp1.pe` → verificar contadores reales en `/administracion`.
- [ ] **HU-30 · Validación del flujo con usuario final**: Usar los instrumentos de `docs/validacion/` con periodistas reales (pendiente externo).
