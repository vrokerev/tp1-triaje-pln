# Matriz inicial HU-11

Fuente funcional: HU-11 completa, «Identificación única de análisis», cuatro criterios y tres Gherkin. Rol original: integrante del equipo de desarrollo; usuario operativo actual: Verificador. Se revisaron Memoria/Capstone RF05, Content/Analysis, flujos HU-07 a HU-10, contratos, pantallas e idempotencia.

| Criterio original | Implementación prevista | Prueba | Evidencia |
|---|---|---|---|
| CA01 Cada análisis recibe un identificador único generado por el backend. | Columna formal_code, secuencia PostgreSQL, UNIQUE/NOT NULL/CHECK; formato AN- seguido de 12 dígitos, no fijado por el backlog | Creación TEXT/URL/FILE/IMAGE, concurrencia y rechazo de identidad del cliente | SQL real, API y Chromium |
| CA02 La fecha y hora de creación se registran de forma automática. | Reutilizar Analysis.created_at TIMESTAMPTZ con default PostgreSQL, devolver UTC y mostrar America/Lima; sin inventar procesamiento | Tiempo de base, persistencia y cambio de día UTC/Perú | Lectura nueva conexión, UI y pruebas de zona horaria |
| CA03 El identificador y la fecha se muestran en el detalle y pueden recuperarse desde la bandeja o historial. | Componente compartido en confirmación/detalle/procesamiento; consulta privada exacta por código desde Bandeja | Recuperar código/fecha propios, abrir detalle y recargar; 401/403/404 | Chromium cinco anchos y API con PostgreSQL |
| CA04 Un reintento sobre un análisis existente mantiene su mismo identificador. | Respuesta común toma código/fecha guardados, sin generar en GET ni replay; identidad inmutable en SQL | Misma clave/contexto, conflicto, carreras y rollback | Un solo caso/código, fechas iguales y blob intacto |

E1 Creación: contenido válido / crear solicitud / código y fecha automáticos. E2 Dos análisis distintos: dos contenidos / crear análisis / códigos diferentes. E3 Reintento: análisis existente / repetir solicitud permitida / conservar código original. No se implementa reintento de ejecución PLN de historias posteriores.

Decisiones: preservar code técnico y UUID; añadir formal_code independiente y asignarlo a históricos determinísticamente por created_at/id sin cambiar otros valores. Secuencia global del esquema/base sin reinicio anual ni promesa de continuidad: rollback puede consumir números. Fecha HU-11 es creación de Analysis, no creación de Content ni inicio/final de procesamiento. Migración aditiva y comprobación de columnas originales antes/después. Consulta desde Bandeja limitada a código exacto propio, sin listado, filtros, búsqueda avanzada ni HU-19 completa. HU-06/HU-09 conservan estado PARCIAL; no se implementa HU-12.
