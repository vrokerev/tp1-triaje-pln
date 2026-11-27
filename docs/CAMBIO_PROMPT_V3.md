# Correccion del prompt de Foundry

El prompt activo es `tp1-triage-v3`. La llamada real v2 respondio HTTP 200 pero pidio mas informacion en lenguaje natural. La causa interna del deployment no esta demostrada.

La nueva solicitud mantiene SYSTEM y USER. SYSTEM resume el objetivo y las restricciones. USER incluye una tarea explicita, un ejemplo de formato JSON y los datos separados en `untrusted_content` y `unverified_context`. El modelo debe analizar incluso textos ficticios y expresar limitaciones dentro de la explicacion. Se solicita temperatura cero para reducir variacion; no garantiza determinismo ni cumplimiento del contrato.

El hash de version incluye SYSTEM y TASK. `prompt_v2.py` conserva la plantilla anterior con su hash original. El verificador historico v2 bloquea nuevas ejecuciones con otra version activa, para evitar atribuir resultados v3 al presupuesto o evidencia v2.

No se fuerzan `json_object` ni `json_schema` sin comprobar soporte del deployment concreto. Se conserva la validacion estricta de tipos, campos y evidencia literal. No hay reparacion de JSON, conversion de prosa a prioridades ni reintentos automaticos.

El backend local fue reiniciado con la nueva version. Durante la preparacion no se invoco Azure. Posteriormente el usuario autorizo una llamada adicional v3, registrada en un presupuesto independiente de un intento, conservando los dos intentos iniciales y el intento v2.

## Prueba real v3 y ajuste de lectura

El 6 de noviembre a las 22:05, hora de Lima, Foundry respondio HTTP 200 al caso `AN-000000000003` con `phi4-mini-instruct`, prompt v3 y 487 tokens reportados (380 entrada y 107 salida). Devolvio un objeto JSON completo envuelto en un bloque Markdown `json`. La normalizacion inicial v1 rechazo ese envoltorio; la evidencia original se conserva en `evidencias/integral-foundry-v3.json`.

La normalizacion v2 admite exclusivamente un bloque completo con etiqueta `json` o sin etiqueta, sin prosa exterior ni bloques adicionales. No repara JSON ni transforma valores. Aplica los mismos limites, rechazo de claves duplicadas, tipos estrictos y comprobacion de evidencia literal. El hash y el texto original incluyen el envoltorio y permanecen intactos.

Se revalido solo el caso v3 mediante la API, sin otra inferencia: VALID/PERSISTED, prioridad LOW y score 10. Una conexion nueva a PostgreSQL y la recarga del navegador confirmaron persistencia. Los tres presupuestos permanecieron sin cambios durante la revalidacion. Evidencia adicional: `evidencias/foundry-v3-revalidation.json` y capturas `foundry-v3-revalidated-*`.

La explicacion generada afirma que el texto ficticio no requiere revision humana. Esa afirmacion es una limitacion semantica del modelo y contradice el objetivo de supervisar el resultado. Se conserva como respuesta original, sin presentarla como validacion editorial. El exito estructural de este caso no demuestra calidad general ni garantiza que todas las respuestas futuras cumplan el contrato.

La bateria posterior al ajuste aprobo 126 pruebas de normalizacion, prompt y presupuesto con proveedor simulado y PostgreSQL aislado; Ruff aprobo. Evidencia: `.local/foundry-v3-envelope-tests.xml`. El presupuesto real v3 de un intento esta agotado; las futuras solicitudes siguen usando v3 pero requieren presupuesto disponible. No se habilito consumo ilimitado.

Validacion: la bateria seleccionada de prompt, presupuesto, transporte y normalizacion ejecuto 157 casos. Inicialmente pasaron 155 y fallaron dos fuentes JPG/PNG porque Windows bloqueo el script OCR no firmado. Se agrego `-ExecutionPolicy Bypass` exclusivamente al proceso PowerShell que ejecuta el script fijo del repositorio, sin modificar la politica persistente de Windows. Las seis pruebas de fuentes pasaron en la repeticion, incluidos ambos fallos originales. Ruff aprobo todos los archivos modificados. Evidencias locales: `.local/foundry-v3-tests.xml` conserva el resultado inicial y `.local/foundry-v3-source-tests.xml` la repeticion corregida. Los proveedores de estas pruebas son simulados; no demuestran comportamiento del deployment real.

## Consulta de consumo en Azure

En Azure Portal: Grupos de recursos, `rg-tp1-desinformacion`, recurso principal `foundry-tp1-meneses`, Supervision, Metricas. No seleccionar el proyecto hijo `tp1-desinformacion`.

En el explorador buscar `Model Requests`, `Input Tokens`, `Output Tokens` o `Total Tokens` en la categoria Models, usar Suma y filtrar por `ModelDeploymentName=Phi-4-mini-instruct`. La llamada v2 se ejecuto el 6 de noviembre de 2026 a las 21:51 en Lima, o el 7 de noviembre a las 02:51 UTC. La API reporto 89 tokens de entrada y 95 de salida; otras llamadas al mismo deployment pueden sumar mas uso.

Para importes: suscripcion Azure for Students, Administracion de costos, Analisis de costos, filtro del recurso principal. Los datos de costos llegan con retraso y no equivalen a las metricas inmediatas de tokens.

Referencia: https://learn.microsoft.com/en-us/azure/foundry/foundry-models/how-to/monitor-models
