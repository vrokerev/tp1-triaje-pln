# Diagnostico de demoras intermitentes

Los casos 018 y 019 recibieron HTTP 200 y quedaron validados en aproximadamente 4,4 y 3,6 segundos. Los casos 017 y 020 terminaron con PROVIDER_TIMEOUT, sin respuesta confirmada dentro del limite de 60 segundos. No hay HTTP 429 registrado que demuestre cuota excedida de Azure. El bloqueo de los siguientes registros es independiente: se consumieron los diez intentos locales autorizados.

Se realizaron tres GET autenticados de metadatos del deployment, sin inferencias. DNS IPv4, TLS y autenticacion respondieron correctamente: HTTP 200 en 947, 759 y 873 ms. Esto demuestra conectividad basica en ese momento, no disponibilidad ni latencia del procesamiento de inferencias. Los registros antiguos no contienen la fase de red y no permiten atribuir con certeza la causa del timeout a capacidad Azure o red.

Se agrego diagnostico de fase a los errores futuros: conexion, TLS, envio, espera de encabezados y lectura de respuesta. Solo se conservan etiquetas fijas, duracion, limite, confirmacion de envio completo y, si existe, status HTTP e ID publico de solicitud. No se registran mensajes, claves, cuerpos, hosts ni detalles privados del trace. Una fase de envio completo tampoco demuestra que el modelo haya ejecutado o facturado el analisis.

La conexion tiene un limite de hasta diez segundos dentro del plazo total existente de sesenta; la espera de inferencia no se incremento. No hay reintentos automaticos. Se corrigio tambien el timestamp de respuesta: un timeout sin HTTP no se marca como respuesta recibida solo por tener metadatos diagnosticos.

Dieciseis pruebas locales de timeout, red y contrato con proveedor simulado aprobaron. El caso de timeout verifica que se identifica la espera de encabezados y no se inventa una fecha de respuesta. Evidencia local: `.local/foundry-timeout-diagnostics-tests.xml`.

Antes de otras inferencias, revisar Service Health y Resource Health de la suscripcion y el recurso, junto con ModelRequests dividido por StatusCode. No se restablecio el presupuesto ni se enviaron nuevos analisis durante este diagnostico.

Referencia oficial: https://learn.microsoft.com/en-us/azure/foundry/how-to/stay-informed-service-health
