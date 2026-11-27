# Registro y procesamiento automatico de texto

Al pulsar Registrar contenido en la modalidad Texto, la app guarda el caso, abre Procesamiento y solicita el analisis una sola vez. Al recibir un resultado normalizado valido, navega automaticamente a Resultado. El rechazo de Azure, el timeout o una salida invalida se muestran como revision manual requerida, sin inventar puntajes ni repetir inferencias.

Una marca de accion de un solo uso en sessionStorage contiene unicamente el ID del caso. Se consume antes de enviar el POST; la proteccion de concurrencia y el presupuesto persistente del backend siguen siendo la autoridad. Abrir un caso existente o recargar no arma una nueva solicitud. Los casos previamente registrados, como el 009, conservan su consulta y boton manual; no se procesan todos de forma retroactiva.

El flujo automatico se implemento para el registro de Texto solicitado por el usuario. Enlace y Archivo conservan su flujo explicito, porque primero necesitan recuperacion o extraccion de texto.

## Autorizacion y configuracion

El usuario autorizo hasta diez llamadas adicionales para pruebas desde la app. Campaña independiente `tp1-interactive-10`, presupuesto total de diez reservas, sin reset diario y sin borrar presupuestos anteriores. La configuracion queda persistida en el .env privado. Cada registro de texto nuevo puede consumir una llamada al completar el guardado.

El limite diario tecnico es 20 para que las llamadas de campañas previas no reduzcan artificialmente las diez nuevas; el limite efectivo adicional sigue siendo diez en total. Timeout del proveedor: 60 segundos. No hay reintentos automaticos. Se mantienen el modelo Phi-4-mini-instruct y el endpoint existente.

## Prueba autentica y problemas encontrados

Se emplearon seis intentos del presupuesto autorizado, con casos distintos y sin reenviar los anteriores:

| Caso | Configuracion | Resultado |
|---|---|---|
| 011 | Prompt v5, texto | Timeout de 45 segundos. Sin resultado confirmado. |
| 012 | Prompt v5, texto | HTTP 200, dos explicaciones distintas bajo la misma clave. Rechazo correcto por ambiguedad. |
| 013 | Prompt v5, json_schema | HTTP 422. La solicitud de esquema estricto probada fue rechazada; no demuestra soporte utilizable de este formato. |
| 014 | Prompt v6, json_object | Timeout de 60 segundos. No se dejo activado ese formato. |
| 015 | Prompt v6, texto | HTTP 200, saltos de linea escapados y cita no literal. Rechazo, sin reparar valores. |
| 016 | Prompt v7, texto | HTTP 200, VALID/PERSISTED, LOW, 30/100. Navegacion automatica a Resultado, recarga conservada y un solo POST. |

El prompt v7 presenta las instrucciones como texto directo y los datos como JSON separado, evitando encerrar tambien las instrucciones en una cadena JSON. Se refuerza que las citas sean literales; si no se pueden citar, debe usar una lista vacia. Se conserva la obligacion de revision humana y el rechazo de claves duplicadas con valores ambiguos.

La prueba final fue el 6 de noviembre de 2026 a las 22:38, hora de Lima, caso local `AN-000000000016`, UUID `d50b83b8-5f3c-471e-9a47-fcc37e77b9ee`. El proveedor reporto 490 tokens (363 entrada y 127 salida), con respuesta en 3895 ms. Explicacion: Se sugiere verificar la existencia del taller y confirmar la informacion proporcionada. Requiere revision humana.

Quedan cuatro intentos de los diez autorizados al cerrar esta verificacion, si no se han realizado otros envios desde la app. El caso 016 de esta instalacion no es el caso historico 016 de la computadora anterior: los UUID son diferentes.

Evidencia final: `evidencias/automatic-analysis-flow-6.json` y captura `evidencias/automatic-analysis-flow-6-result-1280.png`. Los manifiestos privados se conservan en .local y bloquean repetir un intento incierto. Verificadores: `scripts/verify-automatic-flow.py` y `.cjs`; requieren bandera explicita y presupuesto autorizado.

## Validacion

167 pruebas de interfaz aprobadas, incluidas pruebas con StrictMode que cubren doble clic, accion automatica unica, navegacion al resultado, reapertura sin repeticion y rechazo sin resultado inventado. Compilacion TypeScript/Vite aprobada. 48 pruebas backend del contrato, formatos, politica, presupuesto y construccion de mensajes aprobadas con proveedor simulado. Ruff aprobado. La regresion adicional se conserva en `.local/automatic-flow-backend-regression.xml`.

La regresion adicional obtuvo 148 aprobadas y un fallo por heredar el nombre de campaña del .env privado en el caso de configuracion ausente. Se corrigio el aislamiento: la variable se sobrescribe explicitamente con vacio, el validador la convierte en None y tambien se fuerza formato text en pruebas. La repeticion del caso afectado y los diez casos de presupuesto aprobo (11/11), sin consumo cloud. Evidencia: `.local/automatic-flow-isolation-tests.xml`. No se suman esos diez casos de presupuesto una segunda vez al total de pruebas distintas.

Este exito acredita un recorrido completo real; no garantiza que todas las respuestas del modelo cumplan el contrato ni que Azure este siempre disponible. Los fallos siguen conservando el caso y requieren revision humana.
