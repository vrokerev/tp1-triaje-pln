# Interpretación previa de HU-06

Antes de modificar el frontend se verificaron las 121 pruebas de HU-01..05 y los cuatro accesos demo. Docker/PostgreSQL/Azurite y los servidores existentes se reutilizaron.

Fuente: HU-06 completa en `Contexto/HU_TP1_30_Historias_Usuario.docx`, cuatro CA y tres escenarios. Se revisaron Memoria, Capstone (figuras de vistas 1–4 y 5–8) y el plugin Figma; este último conecta frames y no contiene una aplicación web.

Se implementará la adaptación visual/navegación de ocho vistas conservando autenticación, roles y jerarquía reales. Bandeja, Nuevo análisis, Procesamiento, Resultado, Historial y las operaciones futuras de Supervisión mostrarán «Funcionalidad pendiente de implementación», sin registros, estadísticas ni acciones simuladas.

CA01/CA04 se comprobarán sobre las ocho presentaciones. CA02 se verificará íntegramente para las funciones existentes y quedará pendiente en las acciones futuras. CA03 se verificará técnicamente en tablas operativas de Administración, pero su cobertura en Bandeja/Historial dependerá de sus historias. Los escenarios E1/E2 tendrán evidencia real de login y administración y cobertura parcial de las demás vistas. E3 exige registros/acciones de una Bandeja o Historial real: quedará pendiente. No se sustituye por una tabla inventada ni se declarará DONE por presentar placeholders.

Las vistas comunes futuras serán presentaciones sin datos de negocio, disponibles a sesiones válidas de los tres roles; esto no otorga permisos sobre operaciones futuras. Supervisión y Administración conservan sus restricciones HU-03. No se amplía el backend ni se implementa HU-07.
