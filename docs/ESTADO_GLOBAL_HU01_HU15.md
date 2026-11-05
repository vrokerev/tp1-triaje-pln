# Estado global HU-01 a HU-15

Fecha: 5 de noviembre de 2026, America/Bogota. Fuente: backlog original inalterado, entregas individuales y evidencias ejecutadas. **Cierre del incremento HU-15: 12 historias COMPLETADAS y tres PARCIALES.** HU-06, HU-09 y HU-12 conservan pendientes originales. Regresión final: **838 pruebas aprobadas**, cero fallos. Se alcanzó la presentación funcional hasta HU-15; no se declara 15/15 completas.

## Estado individual y demostrabilidad

| HU | Nombre original | Estado | Alcance demostrado / límite |
|---|---|---|---|
| HU-01 | Estructura inicial del proyecto | COMPLETADA | React/FastAPI separados, configuración, readiness y arranque reales. |
| HU-02 | Persistencia relacional del sistema | COMPLETADA | PostgreSQL, SQLAlchemy/Alembic, relaciones/restricciones y transacciones reales. |
| HU-03 | Inicio de sesión por roles | COMPLETADA | Argon2id, sesiones HttpOnly, login/logout/revocación y permisos backend. |
| HU-04 | Administración de usuarios y roles | COMPLETADA | Administración autorizada, roles vigentes y trazabilidad de cambios conforme a su alcance. |
| HU-05 | Relación supervisor–verificador | COMPLETADA | Jerarquías y permisos reales, preservación de relaciones. |
| HU-06 | Interfaz web adaptable | PARCIAL | Layout/navegación y funciones disponibles adaptables; acciones y tablas futuras de Bandeja/Historial pendientes. |
| HU-07 | Ingreso de contenido textual | COMPLETADA | Registro, idempotencia, contenido original y consulta privada en PostgreSQL. |
| HU-08 | Registro de enlaces como fuente | COMPLETADA | URL conservada, texto manual/extracción y protección de solicitudes externas conforme a pruebas. |
| HU-09 | Adjuntos documentales e imágenes | PARCIAL | PDF/DOCX/JPG/PNG, extracción/OCR, objetos y referencias reales en Azurite; Azure cloud no verificado. |
| HU-10 | Registro de contexto del contenido | COMPLETADA | Contexto validado, conservado y recuperado junto al contenido. |
| HU-11 | Identificación única de análisis | COMPLETADA | UUID, código formal AN-12 dígitos, fecha y consulta privada exacta; identidad inmutable. |
| HU-12 | Integración de PLN mediante backend | PARCIAL | Adaptador y flujo probados con proveedor HTTP controlado; Foundry auténtico no invocado. |
| HU-13 | Normalización de respuesta del PLN | COMPLETADA | JSON/contrato estricto, niveles, score, indicadores/evidencia y persistencia atómica; raw conservado. |
| HU-14 | Presentación de prioridad del caso | COMPLETADA | Alta/Media/Baja desde DB, coherentes en Resultado/detalle/fila individual; sin prioridad ficticia. |
| HU-15 | Visualización de score de priorización | COMPLETADA | Puntaje entero 0..100 desde DB, cero válido, mismas tres vistas y sin número final no validado. |

## Criterios pendientes en historias parciales

**HU-06:** CA01/CA04 tienen evidencia del layout de las ocho vistas; CA02 permanece parcialmente cubierto donde las acciones de negocio aún no existen y CA03 no puede darse por completo para tablas reales de Bandeja/Historial. E1/E2 están verificados en las funciones disponibles, con alcance parcial de vistas futuras. E3 («Tabla con varias columnas»: consultar Bandeja/Historial en pantalla estrecha y acceder a registros/acciones) continúa pendiente del listado real y acciones autorizadas en historias posteriores. Una fila exacta por código demuestra navegación y consistencia, pero no sustituye esa tabla completa.

**HU-09:** CA02 exige «Los archivos admitidos se guardan en Azure Blob Storage y se registra su referencia y metadatos en PostgreSQL». La referencia/metadata y lectura íntegra son reales, pero el servicio probado es **Azurite local**. Falta ejecutar subida, referencia privada y recuperación/hash en Azure Blob cloud auténtico, con configuración y autorización específicas. Los escenarios de almacenamiento E1/E2 tienen evidencia local, sin prueba cloud. CA01/CA03/CA04/CA05 y rechazos/extracción tienen evidencia local. No equiparar compatibilidad SDK con ejecución cloud.

**HU-12:** CA01 exige un módulo que **invoca Microsoft Foundry**; existe el adaptador, pero falta su invocación auténtica autorizada. El contrato de CA02, protección de CA03, persistencia de modelo/prompt de CA04 y distinción de fallos de CA05 se probaron con un servidor HTTP controlado. E1 sigue sin ejecución genuina. Al autorizarla deberá confirmarse CA04 con metadatos efectivos y el contrato/límites reales del deployment. No presentar la etiqueta del modelo en un fixture como evidencia de haber usado Phi-4-mini-instruct.

## Aplicación principal y demostración controlada

Principal: http://127.0.0.1:5173/ingresar, API http://127.0.0.1:18080. Permite autenticación y roles, administración y jerarquías autorizadas, registro de texto/enlace/archivos, contexto, identidad, consulta de contenido y descarga privada, consulta individual por código y estados sin resultado. Los 15 casos históricos principales permanecen intactos y sin procesamiento automático. La extracción de una URL real depende de disponibilidad/permisos de la fuente; un fallo se informa sin inventar texto.

Demo aislada: http://127.0.0.1:5176/ingresar, API 18084, mismo esquema persistente y cuatro cuentas conservadas. Permite demostrar transporte HTTP controlado, normalización, prioridad y presentación de resultados válidos, además de pendiente e inválido. PostgreSQL, FastAPI, navegador y persistencia son reales; **la inferencia externa es un doble HTTP explícito**. No son noticias reales evaluadas ni resultados científicos de Phi-4-mini-instruct. La principal y la demo comparten código de presentación y permisos, pero no sus casos ni configuración del proveedor.

Las cuentas son `demo.verificador@tp1.invalid`, `demo.editor@tp1.invalid`, `demo.editor2@tp1.invalid` y `demo.admin@tp1.invalid`. Contraseñas exclusivamente en el archivo privado local `docs/local/ACCESOS_DEMO_LOCAL.txt`; no regenerarlas ni proyectar ese archivo.

## Evidencia real y evidencia ausente

Verificado localmente: PostgreSQL con migraciones hasta `0008_indicator_order`, INSERT/COMMIT/lectura desde conexión nueva, restricciones y relaciones; objetos privados en Azurite con recuperación/SHA-256; autenticación por HTTP/Chromium; autorización por rol y ambas relaciones de propiedad; API/React/Chromium sin interceptar DB; validación del proveedor controlado y conservación de raw/indicadores/score/identidad. Pruebas unitarias UI usan dobles HTTP y no se presentan como prueba de persistencia.

La entrega HU-14 registró **762 pruebas** y 30 capturas; sus evidencias originales están archivadas en `docs/evidencias/baseline-hu14`. La entrega HU-15 registra **838 aprobadas: 508 backend, 159 frontend y 171 Chromium**, con 30 capturas nuevas en cinco anchos. Ver `docs/evidencias/hu15-verificacion.json`. Los subconjuntos de pruebas no se suman nuevamente a las baterías completas.

**No ejecutado:** Azure Blob Storage cloud, Microsoft Foundry auténtico, despliegue productivo Azure, validación científica/calibración del modelo, validación con periodistas de HU-30 ni auditoría independiente integral de seguridad. No se crearon recursos facturables ni se activó consumo. Score 75 de 100 no significa 75 % de falsedad ni certeza factual.

## Dependencias y próximos pasos por prioridad

1. Ensayar el bloque ya implementado hasta HU-15 con casos preparados, capturas y pruebas; conservar una demostración local reproducible sin depender de conexión cloud durante la exposición.
2. Para cerrar HU-12: solicitar autorización de consumo específica, contar con recurso/deployment genuinos de Phi-4-mini-instruct, credenciales solo backend, límites efectivos y un texto ficticio autorizado. Ejecutar el verificador cloud existente únicamente después de esa autorización, conservando evidencia sanitizada de respuesta/modelo/prompt/estado. No se ejecuta como parte de este incremento.
3. Para cerrar HU-09: disponer de Blob Storage cloud privado autorizado, configurar secretos fuera del repo y probar subida/lectura/hash de un adjunto controlado y su referencia PostgreSQL. Revisar permisos y ciclo de vida de ese material con el responsable antes de ejecutar pruebas cloud.
4. Para cerrar HU-06: implementar, bajo autorización futura y según backlog, los listados/acciones reales de Bandeja/Historial y sus adaptaciones; repetir CA02/CA03/E3 en móvil con registros propios reales. No ampliar HU-15 para simularlos.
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
7. Cerrar con la tabla de estados exacta: mostrar los tres pendientes reales y los permisos/configuraciones que aún requieren. No afirmar 15/15 ni una inferencia cloud que no ocurrió.

Fuentes de evidencia: entregas `docs/ENTREGA_HU01_HU02.md`, `docs/ENTREGA_HU03.md` a `docs/ENTREGA_HU15.md`, XML/JSON y capturas en `docs/evidencias`. El informe HU-15 contiene los comandos exactos de su demostración y verificación.
