# Plan previo HU-14

Fuente: HU-14 íntegra del DOCX original, **Presentación de prioridad del caso**. Rol Verificador. Descripción: «Como verificador, quiero visualizar una recomendación de prioridad Alta, Media o Baja, para identificar qué casos requieren una revisión preferente.» Se revisaron Memoria/Capstone, contrato/normalizador HU-13, modelo Analysis, Resultado/Bandeja/Procesamiento, componentes UI y referencias del prototipo local. Línea base 2436d25, árbol limpio; batería anterior en verificación antes de programar.

| Criterio original | Implementación prevista | Evidencia esperada |
|---|---|---|
| CA01 El resultado muestra exactamente uno de los niveles Alta, Media o Baja cuando existe un análisis validado. | Proyección backend desde Analysis VALID + PERSISTED; componente compartido con una etiqueta, usando traducción HU-13 | Tres niveles leídos de PostgreSQL, una recomendación visible y recarga |
| CA02 La bandeja muestra el mismo nivel de prioridad almacenado para cada análisis. | Consulta exacta privada existente: una fila real del caso solicitado, prioridad compartida y acceso a su detalle/resultado | Misma prioridad/código en fila, detalle y Resultado, cinco anchos |
| CA03 La interfaz identifica el valor como prioridad de revisión, no como veredicto verdadero/falso. | Texto explícito de revisión humana, etiqueta legible sin dependencia exclusiva de color | UI real, teclado, contraste y capturas |
| CA04 Un análisis sin respuesta válida no muestra una prioridad definitiva. | Niveles/etiquetas NULL y mensaje seguro para PENDING, ejecución, raw sin normalizar, INVALID, ERROR y fallo externo | API PostgreSQL y Chromium; sin Baja predeterminada ni inferencias desde score/raw |

Gherkin original: E1 análisis validado HIGH / abrir detalle / Alta como recomendación de revisión. E2 análisis validado en Bandeja / abrir detalle desde su fila / misma prioridad. E3 análisis con error / consultar resultado / no presentar prioridad automática válida.

Interpretación acotada de CA02/E2: la Bandeja dispone de una consulta individual real. Su resultado se presenta como una fila consultada por código, sin simular un listado general. Esta fila permite ejecutar el recorrido Gherkin. No se implementan registros generales, contadores, filtros, búsqueda avanzada ni HU-19/20. Cada código propio recuperado utiliza la misma proyección desde DB; la interfaz identifica expresamente el alcance individual.

Decisiones: sin migración ni segundo almacén, sin clasificación por score y sin traductor React. Reutilizar LABELS de HU-13 y centralizar habilitación VALID/PERSISTED en backend. Ampliaciones compatibles de DTO para Resultado, detalle, estado y consulta por código; niveles nulos si no son elegibles. Resultado conserva la inspección técnica HU-13 en un desplegable accesible, sin presentar score como experiencia HU-15. Mostrar prioridad también en el detalle al que apunta la fila; refrescarlo al cambiar entre Procesamiento/detalle, sin invocar al proveedor.

Preservación: firmas previas de 15 casos principales/ocho archivos y 13 casos/cuatro usuarios de demo capturadas. Reutilizar esquema y runner persistente 5176/18084; preparar cinco fixtures HU-14 idempotentes mediante API y proveedor HTTP controlado. Ningún resultado válido previo se modifica. No llamadas cloud, cambios de credenciales ni modificaciones de Contexto. HU-06/HU-09/HU-12 siguen PARCIALES. No avanzar a HU-15.
