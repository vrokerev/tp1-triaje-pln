# Estado global HU-01 a HU-15

Fecha: 6 de noviembre de 2026, America/Bogota. **14 historias COMPLETADAS y una PARCIAL (HU-09)**. HU-06 incorpora Bandeja/Historial reales, paginados y protegidos, con evidencia responsive. HU-12 conserva las dos llamadas autenticas anteriores; la API key fue revalidada por metadata 200 frente a 401 sin credencial. Prompt v2 preparado y probado offline, sin nuevas inferencias a falta de autorizacion adicional. Regresion: **892 aprobadas (542 backend, 164 frontend, 186 Chromium)**. [Cierre integral](CIERRE_INTEGRAL_HU01_HU15.md). No se implemento HU-16.

## Estado individual y demostrabilidad

| HU | Nombre original | Estado | Alcance demostrado / límite |
|---|---|---|---|
| HU-01 | Estructura inicial del proyecto | COMPLETADA | React/FastAPI separados, configuración, readiness y arranque reales. |
| HU-02 | Persistencia relacional del sistema | COMPLETADA | PostgreSQL, SQLAlchemy/Alembic, relaciones/restricciones y transacciones reales. |
| HU-03 | Inicio de sesión por roles | COMPLETADA | Argon2id, sesiones HttpOnly, login/logout/revocación y permisos backend. |
| HU-04 | Administración de usuarios y roles | COMPLETADA | Administración autorizada, roles vigentes y trazabilidad de cambios conforme a su alcance. |
| HU-05 | Relación supervisor–verificador | COMPLETADA | Jerarquías y permisos reales, preservación de relaciones. |
| HU-06 | Interfaz web adaptable | COMPLETADA | Ocho vistas, tablas multicolumna reales de casos propios, paginacion, scroll, teclado/foco y acciones de consulta; cinco anchos. No incluye HU-25. |
| HU-07 | Ingreso de contenido textual | COMPLETADA | Registro, idempotencia, contenido original y consulta privada en PostgreSQL. |
| HU-08 | Registro de enlaces como fuente | COMPLETADA | URL conservada, texto manual/extracción y protección de solicitudes externas conforme a pruebas. |
| HU-09 | Adjuntos documentales e imágenes | PARCIAL | PDF/DOCX/JPG/PNG, extracción/OCR, objetos y referencias reales en Azurite; Azure cloud no verificado. |
| HU-10 | Registro de contexto del contenido | COMPLETADA | Contexto validado, conservado y recuperado junto al contenido. |
| HU-11 | Identificación única de análisis | COMPLETADA | UUID, código formal AN-12 dígitos, fecha y consulta privada exacta; identidad inmutable. |
| HU-12 | Integración de PLN mediante backend | COMPLETADA | Dos HTTP 200 autenticos; modelo/prompt y raw persistidos. Caso integral INVALID correctamente rechazado por HU-13; sin prioridad/score. |
| HU-13 | Normalización de respuesta del PLN | COMPLETADA | JSON/contrato estricto, niveles, score, indicadores/evidencia y persistencia atómica; raw conservado. |
| HU-14 | Presentación de prioridad del caso | COMPLETADA | Alta/Media/Baja desde DB, coherentes en Resultado/detalle/fila individual; sin prioridad ficticia. |
| HU-15 | Visualización de score de priorización | COMPLETADA | Puntaje entero 0..100 desde DB, cero válido, mismas tres vistas y sin número final no validado. |

## Criterios pendientes en historias parciales

**HU-09:** CA02 exige «Los archivos admitidos se guardan en Azure Blob Storage y se registra su referencia y metadatos en PostgreSQL». La referencia/metadata y lectura íntegra son reales, pero el servicio probado es **Azurite local**. Falta ejecutar subida, referencia privada y recuperación/hash en Azure Blob cloud auténtico, con configuración y autorización específicas. Los escenarios de almacenamiento E1/E2 tienen evidencia local, sin prueba cloud. CA01/CA03/CA04/CA05 y rechazos/extracción tienen evidencia local. No equiparar compatibilidad SDK con ejecución cloud.



## Aplicación principal y demostración controlada

Principal: http://127.0.0.1:5173/ingresar, API http://127.0.0.1:18080. Permite autenticación y roles, administración y jerarquías autorizadas, registro de texto/enlace/archivos, contexto, identidad, consulta de contenido y descarga privada, consulta individual por código, Bandeja/Historial paginados desde PostgreSQL y estados sin resultado. Los 15 casos históricos principales permanecen intactos y sin procesamiento automático. Se añadió un único caso ficticio real, AN-000000000016, UUID aaae58c8-dfa7-452a-b5c4-8d2bba4c106f: Foundry respondió y HU-13 rechazó su JSON. Son 16 casos principales; el presupuesto de dos llamadas está agotado. Reutilizar su consulta, sin nuevas inferencias. La extracción de una URL real depende de disponibilidad/permisos de la fuente; un fallo se informa sin inventar texto.

Demo aislada: http://127.0.0.1:5176/ingresar, API 18084, mismo esquema persistente y cuatro cuentas conservadas. Permite demostrar transporte HTTP controlado, normalización, prioridad y presentación de resultados válidos, además de pendiente e inválido. PostgreSQL, FastAPI, navegador y persistencia son reales; **la inferencia externa es un doble HTTP explícito**. No son noticias reales evaluadas ni resultados científicos de Phi-4-mini-instruct. La principal y la demo comparten código de presentación y permisos, pero no sus casos ni configuración del proveedor.

Las cuentas son `demo.verificador@tp1.invalid`, `demo.editor@tp1.invalid`, `demo.editor2@tp1.invalid` y `demo.admin@tp1.invalid`. Contraseñas exclusivamente en el archivo privado local `docs/local/ACCESOS_DEMO_LOCAL.txt`; no regenerarlas ni proyectar ese archivo.

## Evidencia real y evidencia ausente

Verificado localmente: PostgreSQL con migraciones hasta `0008_indicator_order`, INSERT/COMMIT/lectura desde conexión nueva, restricciones y relaciones; objetos privados en Azurite con recuperación/SHA-256; autenticación por HTTP/Chromium; autorización por rol y ambas relaciones de propiedad; API/React/Chromium sin interceptar DB; validación del proveedor controlado y conservación de raw/indicadores/score/identidad. Pruebas unitarias UI usan dobles HTTP y no se presentan como prueba de persistencia.

La entrega HU-14 registró **762 pruebas** y 30 capturas; sus evidencias originales están archivadas en `docs/evidencias/baseline-hu14`. La entrega HU-15 registra **838 aprobadas: 508 backend, 159 frontend y 171 Chromium**, con 30 capturas nuevas en cinco anchos. Ver `docs/evidencias/hu15-verificacion.json`. Los subconjuntos de pruebas no se suman nuevamente a las baterías completas.

**No ejecutado:** Azure Blob Storage cloud, despliegue productivo Azure, validación científica/calibración del modelo, validación con periodistas de HU-30 ni auditoría independiente integral de seguridad. No se crearon recursos facturables. Se consumieron exactamente dos inferencias autorizadas al recurso Foundry existente (188 tokens reportados); no se obtuvo una recomendación real normalizada válida. Score 75 de 100 no significa 75 % de falsedad ni certeza factual.

## Dependencias y próximos pasos por prioridad

1. Ensayar el bloque ya implementado hasta HU-15 con casos preparados, capturas y pruebas; conservar una demostración local reproducible sin depender de conexión cloud durante la exposición.
2. HU-12 cerrada: consultar el caso auténtico existente y su evidencia sin repetir inferencias. Una futura mejora versionada del prompt exige comprobar capacidades y nueva autorización de consumo; conservar INVALID y el original de esta ejecución.
3. Para cerrar HU-09: disponer de Blob Storage cloud privado autorizado, configurar secretos fuera del repo y probar subida/lectura/hash de un adjunto controlado y su referencia PostgreSQL. Revisar permisos y ciclo de vida de ese material con el responsable antes de ejecutar pruebas cloud.
4. HU-06 cerrada: conservar regresion responsive de las tablas y acciones reales. La cronologia de registros no representa revisiones/editorial ni completa HU-25; filtros y contadores avanzados permanecen en sus historias.
5. Antes de exponer o desplegar fuera del entorno local: revisar configuración productiva HTTPS/cookies, gestión de secretos, migraciones/respaldo, controles de red y telemetría; realizar auditoría independiente de seguridad y revisión metodológica de la interpretación de los resultados. Estas tareas no se declaran realizadas por pasar tests.

## Riesgos antes de la sustentación

La demo depende de Docker/PostgreSQL/Azurite y de los puertos locales; comprobarlos antes de la exposición. Conservar el archivo privado de accesos y los volúmenes, sin restablecer claves. El runner controlado mantiene un límite diario de solicitudes; reutilizar resultados preparados evita consumirlo. No editar contadores SQL para continuar una demostración.

Una respuesta que supera el contrato HU-13 es estructuralmente válida, no necesariamente correcta en contenido, razonamiento o utilidad periodística. No se ha demostrado calibración del score ni calidad del modelo en una muestra representativa. La seguridad de documentos/OCR, el control de acceso y la protección de secretos tienen pruebas técnicas, pero no certificación, pentest externo ni garantía general frente a todo archivo malicioso. Falta validar ergonomía y comprensión con usuarios reales. No se implementó auditoría completa HU-28 ni métricas HU-29.

## Guion general de demostración

1. Mostrar `/health/ready`, Docker y revisión Alembic. Explicar separación React/FastAPI/PostgreSQL/objetos y proveedor externo.
2. Iniciar sesión con los tres roles; mostrar administración/jerarquías con las funciones ya autorizadas, sin cambiar roles, claves o relaciones de los datos conservados.
3. Como Verificador, registrar un texto ficticio y contexto; mostrar confirmación, código/fecha, recarga y consulta privada. Mostrar registro de URL y adjunto controlado, extracción y recuperación privada, aclarando uso de Azurite.
4. Pasar a demo 5176 e identificar el proveedor controlado. Abrir los casos válidos preparados con las tres prioridades, comparar Resultado/detalle/fila consultada y recargar. Explicar revisión humana y la independencia entre nivel y número.
5. Mostrar pendiente e inválido, conservando código/contenido sin inventar prioridad o puntaje. Abrir la inspección técnica HU-13 y diferenciar contrato válido de verificación factual.
6. Ejecutar pruebas específicas, mostrar la evidencia PostgreSQL y los rechazos de acceso ajeno/sin sesión. Cerrar sesión y comprobar revocación.
7. Cerrar con la tabla de estados exacta: mostrar el pendiente real HU-09 (CA02 cloud). Demostrar la respuesta auténtica en la principal, su INVALID sin score y la evidencia de PostgreSQL; no confundirla con los casos controlados válidos.

Fuentes de evidencia: entregas `docs/ENTREGA_HU01_HU02.md`, `docs/ENTREGA_HU03.md` a `docs/ENTREGA_HU15.md`, XML/JSON y capturas en `docs/evidencias`. El informe HU-15 contiene los comandos exactos de su demostración y verificación.


El cierre Foundry agrega seis pruebas de presupuesto/aislamiento a las 838 anteriores: total 844. Evidencia final: `docs/evidencias/foundry-real-final-verification.json`. Las 227 evidencias raíz originales de HU-15 están conservadas byte por byte en `docs/evidencias/baseline-hu15`. El código AN-000000000016 de la principal puede coincidir con uno del esquema demo: verificar siempre puerto y UUID.


## Incremento integral del 6 de noviembre

La linea base Foundry real (844) se conserva en `evidencias/baseline-foundry-real`. La bateria vigente agrega 28 pruebas backend, cinco UI y 15 Chromium: 892 en total, sin sumar subconjuntos. Se conservan los 16 casos principales, ocho originales, cuatro cuentas y 18 casos demo. No se gasto en nuevas inferencias ni se creo Storage. El usuario confirmo que Storage aun no existe; su plantilla privada y prueba aislada estan preparadas en [AZURE_BLOB_HU09_PREPARADO.md](AZURE_BLOB_HU09_PREPARADO.md). HU-09 no se cierra con Azurite. La autorizacion adicional de una llamada Phi v2 esta pendiente segun la seccion 5.5 del encargo; no se reinicia el ledger anterior.
