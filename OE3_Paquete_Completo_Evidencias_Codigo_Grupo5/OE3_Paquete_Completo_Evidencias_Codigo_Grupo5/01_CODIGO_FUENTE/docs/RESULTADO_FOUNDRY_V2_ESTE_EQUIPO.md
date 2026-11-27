# Resultado de la prueba real de Foundry v2

El 6 de noviembre de 2026 a las 21:51, hora de Lima, se ejecuto una unica llamada adicional autorizada desde React a FastAPI y Microsoft Foundry. Caso local `AN-000000000002`, UUID `00bd1f20-97b1-4e11-855c-61c31b522fcc`. El presupuesto anterior de dos llamadas se conservo; el adicional de un intento quedo consumido.

Foundry respondio HTTP 200 en 4028 ms, con modelo reportado `phi4-mini-instruct`, finish_reason `stop` y 184 tokens reportados (89 entrada y 95 salida). La respuesta fue prosa en espanol solicitando mas informacion. No fue JSON y la validacion devolvio `NORMALIZATION_JSON_INVALID`. Se conservo la respuesta original en PostgreSQL; prioridad y score permanecen nulos. Esto confirma conectividad y autenticacion, pero no un analisis util aceptado por la aplicacion.

La solicitud esta identificada con `tp1-triage-v2`. La recomputacion local del hash de entrada coincide con el guardado. El constructor produce dos mensajes, SYSTEM de 1698 caracteres y USER de 378 caracteres. La cantidad de tokens de entrada reportada resulta llamativa frente al tamano del SYSTEM, pero no demuestra por si sola que Azure lo ignore. No se capturo el procesamiento interno del proveedor y no se atribuye una causa definitiva.

La prueba automatizada del navegador comprobo el flujo, la conservacion de identidad y la ausencia de peticiones directas del navegador a Azure. Una conexion PostgreSQL nueva recupero el resultado. No se repitio la inferencia. Evidencia: `evidencias/integral-foundry-v2.json` y capturas con el mismo prefijo.

El siguiente trabajo es revisar la compatibilidad y construccion de mensajes para este deployment, manteniendo la validacion estricta. Otra inferencia requiere un presupuesto nuevo autorizado; el actual esta agotado. La evidencia historica de otras instalaciones no cambia por este resultado.
