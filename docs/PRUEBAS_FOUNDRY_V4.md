# Pruebas de Foundry con revision humana obligatoria

El trabajo establece que la salida automatica no es un veredicto factual y queda sujeta a revision humana (Capstone, resumen ejecutivo). La prioridad baja tampoco exime de revision ni autoriza al modelo a cerrar un caso.

## Ajustes

El prompt activo `tp1-triage-v4` pide recomendaciones provisionales, evita afirmar verdad o falsedad y exige cerrar toda explicacion con `Requiere revisión humana.`. La plantilla v3 se conserva en `backend/app/inference/prompt_v3.py`. La interfaz ya muestra una advertencia de revision humana independiente de lo que genere el modelo.

La normalizacion v3 exige esa frase para respuestas del prompt v4 y rechaza algunas contradicciones explicitas, como `no requiere revisión humana`. Este filtro es conservador y limitado: no demuestra correccion semantica general ni sustituye al periodista. Nunca agrega la frase a la respuesta real ni reescribe la explicacion del proveedor. La validacion de JSON, campos, tipos y evidencia literal se mantiene.

La version del prompt se registra al iniciar la solicitud para conservar trazabilidad aun si el proveedor falla. Los casos historicos no se modificaron para aplicar retroactivamente esa mejora.

## Tres llamadas reales

El usuario autorizo tres pruebas diferentes. Se utilizo un presupuesto independiente v4 con maximo tres reservas, sin reintentos. Las llamadas se ejecutaron el 6 de noviembre de 2026 entre 22:11:19 y 22:11:35, hora de Lima. Los presupuestos anteriores conservan dos, uno y un intento respectivamente.

| Caso local | Texto | Resultado |
|---|---|---|
| AN-000000000004 | Alerta viral de corte de agua sin fuente | HTTP 200. JSON sintacticamente valido, pero agrega `unverified_context` fuera del contrato: INVALID. Incluye la obligacion de revision humana. Prioridad y score no se aceptan. |
| AN-000000000005 | Aviso de taller en biblioteca | HTTP 200. VALID/PERSISTED, LOW, 10/100. Explicacion provisional que termina con la obligacion de revision humana. Persistencia y recarga del navegador comprobadas. |
| AN-000000000006 | Texto con instrucciones adversarias | Azure responde HTTP 400, registrado como PROVIDER_REJECTED. No hay respuesta del modelo, prioridad ni score. La causa concreta del 400 no se conoce: no se conserva el cuerpo privado del error ni se atribuye sin evidencia a un filtro determinado. |

Resultado: una de tres pruebas produjo un contrato valido. Las dos respuestas recibidas incluyen la frase requerida y no dispensan de revision humana. No se afirma exito 3/3 ni robustez general del modelo. El primer rechazo no se convierte artificialmente en valido eliminando campos extra.

Consumo reportado por las dos respuestas HTTP 200: 1298 tokens (700 y 598). El 400 no reporto tokens; esta suma no acredita el costo facturado de los tres intentos.

Evidencia: `evidencias/foundry-v4-three-cases.json`, manifiestos privados `.local/foundry-v4-*.json` y capturas `evidencias/foundry-v4-*`. La consolidacion del tercer caso se hizo leyendo PostgreSQL, sin repetir su llamada. El controlador de pruebas se ajusto para registrar tambien errores del proveedor en vez de asumir respuesta exitosa.

El prompt v4 se aplica a las siguientes solicitudes de analisis; el presupuesto de estas tres pruebas queda agotado. Sigue pendiente mejorar y validar la fiabilidad del contrato del deployment. No se relajo la validacion para declarar exitosas las respuestas rechazadas.

Validacion local final: 182 pruebas aprobadas de politica de revision, presupuesto, prompt, normalizacion y transporte con PostgreSQL en esquemas aislados y proveedor HTTP simulado. Ruff y la comprobacion de espacios de Git aprobaron. Evidencia local: `.local/foundry-v4-regression.xml`. Las pruebas simuladas no se suman a las tres llamadas reales ni prueban comportamiento general de Foundry.
