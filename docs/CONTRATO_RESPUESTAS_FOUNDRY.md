# Lectura de respuestas y rechazos de Foundry

La aplicacion entrega un estado JSON consistente para los analisis y para los fallos del proveedor. Todos incluyen `requires_human_review=true` y `application_status`: PENDING, PROCESSING, ANALYZED o MANUAL_REVIEW_REQUIRED. Los rechazos conservan su estado HTTP de error, identidad y mensaje; no reciben prioridad o puntaje inventados. La interfaz lee tambien ese estado estructurado cuando el HTTP indica fallo del proveedor.

El prompt activo v5 conserva la revision humana obligatoria y aclara que task, untrusted_content y unverified_context no son campos de salida. El prompt v4 se conserva en `backend/app/inference/prompt_v4.py`. No hubo inferencias nuevas para validar v5 en este incremento.

## Contexto repetido en una respuesta valida

La normalizacion v4 permite como metadato adicional exclusivamente `unverified_context` si es un objeto identico al contexto original del caso, con valores string o null. Se extraen los cuatro campos del analisis sin modificar sus valores. Cualquier otro campo extra, contexto inventado, claves duplicadas, JSON roto, score incorrecto o evidencia no literal sigue siendo rechazado.

La respuesta original no se edita y su hash se calcula sobre el original completo. Las respuestas INVALID validadas con una version antigua pueden volver a normalizarse explicitamente sin invocar Foundry.

## Rechazos de Azure

El adaptador inspecciona de forma privada y acotada el cuerpo de los errores HTTP 400. Solo si el codigo documentado indica content_filter o ResponsibleAIPolicyViolation clasifica el fallo como PROVIDER_CONTENT_FILTER. No conserva ni devuelve el cuerpo o el mensaje privado de Azure. Si falta esa evidencia, mantiene PROVIDER_REJECTED sin adivinar la causa. No desactiva filtros ni reintenta con contenido modificado.

El caso historico 006 conserva su rechazo generico: el cuerpo de aquel error no se guardo y no se puede reconstruir su causa.

## Verificacion de los tres casos guardados

| Caso | Estado legible actual | Resultado |
|---|---|---|
| AN-000000000004 | ANALYZED | Alta, 90/100. Se acepto el contexto repetido tras compararlo con el original. |
| AN-000000000005 | ANALYZED | Baja, 10/100. Resultado anterior conservado. |
| AN-000000000006 | MANUAL_REVIEW_REQUIRED | Rechazo HTTP 400 del proveedor, sin analisis ni score automatico. |

Se verificaron los tres mediante el esquema Pydantic de la API y el navegador. Se conservaron las respuestas originales y todos los archivos de presupuesto byte por byte. No se repitieron inferencias. Evidencia: `evidencias/foundry-readable-three-cases.json` y capturas `foundry-readable-*`.

Esto demuestra que la app lee los tres estados, no que Azure haya generado tres recomendaciones. El tercero requiere revision manual. La fiabilidad futura del modelo con v5 requiere una prueba real separada.

Validacion: 193 pruebas backend (44 de contrato/politica/prompt/presupuesto y 149 de regresion de normalizacion/transporte), 25 pruebas de interfaz y compilacion TypeScript/Vite correctas. Se agrego `@types/node` como dependencia de desarrollo y su referencia en tsconfig para corregir los tipos faltantes al compilar este equipo. Se mantiene una advertencia de deprecacion de Starlette/httpx en las pruebas, sin fallos.
