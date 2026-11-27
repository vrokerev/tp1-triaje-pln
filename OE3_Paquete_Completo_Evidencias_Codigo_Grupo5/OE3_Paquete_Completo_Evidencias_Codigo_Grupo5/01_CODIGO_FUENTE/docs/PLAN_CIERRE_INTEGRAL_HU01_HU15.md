# Plan de cierre integral HU-01 a HU-15

Fecha: 6 de noviembre de 2026, America/Bogota. Base local limpia `def3102`; 844 pruebas anteriores. Este plan se registra antes de modificar código. Se reinició Docker Desktop y se levantaron PostgreSQL/Azurite conservando volúmenes; Alembic está en `0008_indicator_order`.

## Fuentes y alcance

Fuente principal: backlog completo `Contexto/HU_TP1_30_Historias_Usuario.docx`, en particular HU-06, HU-09 y sus dependencias. Se revisan entregas HU-06/09/12/13/14/15, cierre Foundry, estado global, Memoria/Capstone, diagramas y plugin Figma. Contexto no se edita. La navegación conserva las ocho vistas del diseño. No se habilitan revisión editorial, asignaciones, filtros avanzados, contadores ni HU-16..30.

## Diagnóstico y pruebas de cierre

| Frente | Situación / causa observada | Cambio previsto | Prueba exigida |
|---|---|---|---|
| Reinicio | No había servicios escuchando ni motor Docker al inicio | Recuperar servicios existentes y verificar datos, cuatro cuentas, objetos y sesiones | HTTP readiness, PostgreSQL real, ocho lecturas/hash, preservación de 16 casos y demo |
| Phi v1 | Respuesta auténtica en lenguaje natural que comenta los campos de contexto; había dos mensajes user consecutivos, el último solo con contexto. Es un factor plausible, no causa demostrada del comportamiento interno | Conservar v1; v2 con un único user que contiene texto/contexto delimitados y una tarea/contrato explícitos. No relajar HU-13 | Pruebas locales de tipos, límites, Unicode, instrucciones maliciosas, markdown, tres prioridades, extremos e indicadores |
| API / formato | Chat Completions funciona; soporte json_object/json_schema del deployment no acreditado | Consultar catálogo/model card/documentación oficial y metadatos sin inferir. No enviar response_format sin soporte acreditado | Evidencia oficial y parámetros enviados por adaptador controlado |
| Consumo | Dos reservas anteriores agotadas y protegidas | Presupuesto adicional independiente, inactivo por defecto, autorizado explícitamente, reservado antes de enviar; ningún reintento automático | Tests de aislamiento/presupuesto y conservación byte por byte del ledger anterior. Inferencia nueva solo tras autorización adicional |
| HU-06 CA01 | Ocho layouts existentes; Bandeja/Historial sin colecciones reales | Tabla reusable de casos propios, consultas paginadas backend y navegación de detalle/resultado | PostgreSQL, cinco anchos, ocho vistas y roles |
| HU-06 CA02 | Faltan acciones de consulta en tablas de Bandeja/Historial | Enlaces autorizados de lectura, carga/error/vacío, paginación, foco/teclado | Chromium sin interceptar API; navegación y recarga |
| HU-06 CA03 / E3 | Tabla individual de búsqueda no demuestra colección multicolumna | Código, fecha, tipo, estado técnico real, prioridad/score solo validado, acciones; scroll de tabla accesible por teclado | 360/390/768/1280/1440, varias filas reales en esquema aislado, acceso a todas columnas/acciones |
| HU-06 CA04 / E1/E2 | Navegación coherente ya existe; etiquetas pendientes deben ajustarse al alcance real | Mantener layout/sidebar/menú y actualizar solo módulos implementados | Escritorio/móvil, foco y ausencia de superposiciones |
| Historial | Backlog prevé consultas de análisis; no hay revisiones humanas implementadas | Mostrar registro cronológico de casos propios y estados existentes, rotulado expresamente sin decisiones/eventos inventados | Orden determinista y paginación sin duplicados, acceso propio y roles rechazados |
| HU-09 CA02 / E1/E2 | SDK Azure funciona en Azurite; no hay connection string cloud configurada ni Azure CLI encontrado | Descubrimiento no destructivo; entorno cloud aislado que reutiliza SDK y API existentes. No cambiar referencias históricas ni configuración Blob principal | Contenedor privado auténtico, upload API, metadatos PostgreSQL, lectura SDK/descarga con SHA-256 y permisos |
| HU-09 CA01/03/04/05 / E3/E4 | Ya hay validación/extracción/OCR y rechazos | Preservar y repetir suites; endurecer separación cloud/local si la inspección lo requiere | Archivos permitidos, límites, sin texto y errores; Azurite real claramente identificado |

## Decisiones de implementación

La consulta de Bandeja/Historial se restringe a Verificador y a doble propiedad (Analysis.requested_by y Content.created_by); no se amplían permisos de Supervisor/Administrador. Historial mostrará cronología de registros existentes, no auditoría editorial futura. Máximo de página validado por backend, orden estable por fecha/UUID, sin operaciones de edición/eliminación.

V1 se conserva con su hash; v2 se versiona para casos nuevos y su hash se persiste con la solicitud. No se reprocesa AN-000000000016 ni se corrige su JSON. Las suites automáticas conservan el aislamiento cloud. Se capturan firmas privadas nuevas de los 16 casos y se archivan evidencias anteriores antes de regenerar reportes.

## Dependencias externas y puertas de ejecución

El documento del usuario exige autorización adicional antes de gastar: preparar corrección/tests primero y solicitar un máximo de una llamada breve, con estimación, cuando esté listo. No reiniciar el ledger anterior. Para Blob se requiere recurso/contenedor privado y credencial autorizada; la API key de Foundry no sirve para Storage. No crear recursos facturables ni cambiar permisos cloud sin autorización. Si no existe acceso, dejar integración verificable preparada y conservar HU-09 parcial.

## Orden y entrega

Diagnóstico y regresión base → prompt v2 offline → Bandeja/Historial y responsive → preparación/prueba Blob según acceso → inferencia v2 según autorización → regresión global y preservación → matrices, cierre integral y commit local sin publicar. No declarar 15/15 si queda CA02 cloud pendiente. Aplicación principal y demo deben quedar operativas.
