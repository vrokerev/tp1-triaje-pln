# Matriz inicial HU-10

HU-10 «Registro de contexto del contenido». Se leyó su descripción completa, sus cuatro criterios y sus tres escenarios en el DOCX original; se revisaron Memoria, Capstone, modelo Content/Analysis y las tres implementaciones de ingreso. No se modifican los originales de Contexto.

| Criterio original | Componente | Operación | Prueba prevista |
|---|---|---|---|
| CA01 La vista Nuevo análisis ofrece campos identificados para origen, autor, canal y motivo. | ContentContextFields compartido por Texto/Enlace/Archivo | Cuatro textos libres opcionales, sin catálogo inventado | UI y Chromium en cinco anchos, teclado/etiquetas |
| CA02 El verificador puede completar los campos disponibles sin que se inventen valores ausentes. | Contrato Pydantic y formulario compartido | Omitido/null/blanco → null; cualquier texto significativo se conserva exactamente | Vacío, parcial, Unicode, saltos, límites y tipos inválidos |
| CA03 El contexto registrado se conserva relacionado con el contenido y el análisis. | Content existente y servicios transaccionales | Mismas transacciones de texto/URL/archivo; clave incluye contexto; sin alterar binario/procedencia | SQL real, Azurite real, concurrencia, rollback, reintento idéntico/409 incompatible |
| CA04 La vista de detalle permite consultar la información contextual guardada. | DTO y ContentDetail | GET privado con cuatro campos, No especificado para ausencias | Lectura SQL nueva conexión, recarga, propiedad/roles y XSS literal |

E1 Contexto completo: texto o fuente / completar y guardar / caso con valores reales. E2 Contexto parcial: solo origen y motivo / guardar / conservar esos datos y dejar vacíos los demás. E3 Consulta posterior: análisis registrado / abrir detalle / visualizar contexto asociado.

Se reutilizan context_origin/context_author/context_channel/context_reason, ya nullable en Content. No se necesitan columnas, entidad nueva ni migración. Límites técnicos previstos: origen 1000, autor/canal 300 cada uno, motivo 2000 caracteres Unicode, suficientes para procedencia/identificación y una justificación breve sin sustituir el contenido principal. NUL y Unicode roto rechazados; no se recortan textos significativos. Ausencias no se infieren de la URL, nombre de archivo o sesión.

HU-06 y HU-09 conservan estado PARCIAL. HU-11 no se implementa; no hay PLN, prompts ni nuevos permisos/editorial.
