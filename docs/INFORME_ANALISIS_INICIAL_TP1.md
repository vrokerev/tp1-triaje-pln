# Informe de análisis inicial y planificación TP1

Fecha: 3 de noviembre de 2026, America/Bogota. Proyecto de Harold Miguel Elias Sanchez y Victor Manuel Meneses Arevalo. Directorio revisado: C:\Users\PC\Desktop\TESIS APLICACION.

Documento previo a programación. Los contratos API, ajustes físicos del esquema y herramientas adicionales de este informe son propuestas para revisión, no componentes implementados ni requisitos nuevos aprobados. Los títulos, descripciones, criterios y escenarios originales del backlog se conservan íntegros en el anexo 1.

## A. Resumen ejecutivo

La aplicación apoya el triaje periodístico: recibe contenido y contexto, recomienda prioridad de revisión y conserva actuaciones humanas. No determina autónomamente verdad o falsedad. El score 0–100 ordena atención y no expresa probabilidad de falsedad. Esto obliga a identificar la salida como recomendación, conservar su procedencia y separarla de decisiones editoriales posteriores. Una falla externa nunca se convierte en prioridad Baja o score cero por defecto.

Recomiendo conservar React, FastAPI, PostgreSQL, Azure Blob Storage y Microsoft Foundry/Phi-4-mini-instruct, con una SPA y un monolito modular de backend. El despliegue Azure propuesto es coherente, pero no hace falta contratarlo íntegramente al comenzar. PostgreSQL local y Azurite sirven para desarrollar; Azurite es emulación y no acredita por sí solo el almacenamiento real en Azure exigido por HU-09.

La carpeta de aplicación contiene exclusivamente Contexto: cinco DOCX, cuatro PDF y nueve imágenes independientes, ocho en images. No existen frontend, backend, migraciones, tests, README ni .git en la carpeta examinada. Ninguna HU está implementada o probada allí. Las narraciones en pasado de Memoria/Capstone y la conformidad OE2 documentan diseño, no demuestran ejecución de OE3.

El backlog contiene 30 HU, 141 criterios y 93 escenarios Gherkin. Suma 157 SP: Sprint 1, 48; Sprint 2, 50; Sprint 3, 59. Las primeras quince suman 70 SP, sin agregar el esfuerzo preparatorio de dependencias futuras. No equivale a setenta horas.

Actualización del equipo durante la revisión: no dispone todavía de suscripción Azure/Foundry; próxima revisión el sábado 7 de noviembre de 2026; ambos integrantes ofrecen dedicación intensiva sin horas numéricas especificadas. Se incorporó además la carpeta TP1_UserFlow_Figma_Plugin_v3 como fuente complementaria de prototipos. Estas condiciones impiden prometer HU-15 para ese sábado.

Primer incremento funcional recomendado: HU-07 con login, permisos y texto realmente almacenado. Objetivo posterior preferente: HU-10, condicionado a Blob real para HU-09 y al cierre de HU-06. HU-15 debe tratarse como meta posterior condicionada a integración real, no como compromiso de esta semana.

Hay una incompatibilidad en la aceptación estrictamente consecutiva: HU-06 exige ocho vistas y acciones esenciales antes de que varias funciones se construyan. HU-11 exige reintento y consulta desde bandeja o historial; HU-14 exige bandeja antes de HU-19. Se pueden preparar partes de HU posteriores sin aceptarlas, como permite la solicitud. Si los criterios completos no se cumplen, HU-06 permanece parcial y el último prefijo aceptado se detiene en HU-05 aunque exista avance técnico en HU-07. No se resolverá declarando DONE a un shell visual.

El calendario público consultado de Microsoft lista retiro de la oferta Phi-4-mini-instruct para el 17 de enero de 2027. No significa desaparición de los pesos ni demuestra acceso en la cuenta del equipo. Verificar la oferta concreta y continuidad antes de comprometer integración. Este informe mantiene el modelo seleccionado. [Calendario oficial](https://learn.microsoft.com/en-us/azure/foundry/openai/concepts/model-retirement-schedule).

## B. Análisis documental

### B1. Cobertura y fuentes

Se extrajo el XML completo de los DOCX, incluyendo párrafos de tablas, encabezados, pies y partes de notas existentes. Se leyeron las treinta HU y sus tablas; se extrajo texto de las ocho páginas PDF y se inspeccionaron sus renders. Se extrajeron y revisaron gráficos incrustados, imágenes independientes y ambos BPMN por segmentos. No se encontraron enlaces externos Figma en las relaciones de los cinco DOCX. El anexo 2 conserva tamaños y hashes SHA-256 de los originales.

| Fuente en Contexto | Contenido y uso |
|---|---|
| HU_TP1_30_Historias_Usuario.docx | 30 tablas, descripción/rol, sprint/prioridad/SP, 141 CA y 93 escenarios. Autoridad funcional; anexo 1 íntegro |
| Memoria_Meneses_Elias.docx | Texto completo, 16 tablas, 10 recursos gráficos: objetivos, 13 RF/8 RNF, backlog, contrato, arquitectura, trazabilidad, protocolo y resultados previstos. Autoridad arquitectónica; no hay mediciones empíricas adjuntas |
| Capstone_Meneses_Elias.docx | Texto completo, 10 tablas, 10 recursos gráficos: problema, objetivos, selección 4.65/4.60/4.60, EAC, principios, arquitectura, trazabilidad y validación. El benchmarking se leyó como sustento documental, no se reprodujo experimentalmente |
| Project-Charter.docx | Texto completo, cuatro tablas y tres recursos gráficos: alcance/exclusiones, hitos de 16 semanas y riesgos. Excluye entrenamiento, veredicto y audio/video nativos |
| Acta Conformidad Objetivo 2 Meneses Elias.docx | Dos tablas, IND001/IND002 del 03/10/2026, logotipo y firmas; conformidad del diseño |
| conformidad-prueba.jpg | Correo de envío y respuesta Conforme del 03/10/2026; no prueba implementación |
| Acta_reunion_1_asesor.pdf | Dos páginas, 05/09: consentimiento, anonimato organizacional, verificación interna SUNAT, reformulación OE, servicio industrializado |
| Acta_reunion_2_asesor.pdf | Dos páginas, 12/09: capas, presentación por rol, frontera Azure/Foundry, seguridad y errores |
| Acta_reunion_3_asesor.pdf | Dos páginas, 19/09: móvil, contadores, código/fecha/hora, orden, contexto, jerarquía, archivos y feedback múltiple |
| Acta_reunion_4_asesor.pdf | Dos páginas, 27/09: consulta Feria, backlog e inicio condicionado a orientación/descarte; no demuestra aprobación de realidad aumentada |
| images/01_c4_contexto.png | Actores, frontend/backend, datos, Blob y proveedor externo |
| images/02_arquitectura_logica.png | Presentación por roles, negocio, integración y acceso a datos/archivos |
| images/03_arquitectura_fisica.png | SWA, App Service, PostgreSQL, Blob, Key Vault, Monitor y Foundry externo |
| images/04_componentes.png | Seguridad/controlador, servicios, adapter, gateway y repositories |
| images/05_modelo_logico_datos.png | Ocho entidades con PK/FK, atributos y relaciones; no se aportó DBML editable |
| images/06_bpmn.png y 06_bpmn_final.png | Registro, persistencia, extracción, proveedor, errores/reintento, revisión, asignación e historial; se prioriza final presente en documentos |
| images/07_casos_uso.png | UC01–UC08, tres actores, reintento como extensión y administración como soporte |

Limitación: el renderizador DOCX falló por ausencia de LibreOffice soffice.exe en el runtime. Sí se pudo leer texto/tablas y abrir las imágenes originales. No se certifica paginación ni posición exacta en Word o ausencia de texto recortado por maquetación. Las referencias bibliográficas completas se leyeron como parte de los documentos; no se hizo auditoría externa de cada artículo. La revisión de Figma local se detalla en B4.

### B2. Contradicciones y tratamiento

| Hallazgo y fuentes | Decisión o pendiente |
|---|---|
| Título antiguo detección en actas frente a triaje en HU/documentos de octubre | Prevalece triaje; no UI de verdadero/falso ni evaluación como detector autónomo |
| OE antiguos en acta 1 frente a documentos y conformidad de octubre | Prevalece OE1 selección, OE2 diseño, OE3 implementación, OE4 validación |
| Charter plantea 16 semanas; Memoria/Capstone 32 | No usar esos hitos como compromiso de esta semana; plan ajustado en G |
| Texto en pasado sin código | Todo pendiente en aplicación; diseño no equivale a integración completada |
| HU-06 incluye ocho vistas y acciones antes de HU posteriores | Preparar responsive desde inicio; aceptación integral pendiente hasta demostrar acciones exigidas. Definir alcance de esenciales con profesor sin reducir criterios unilateralmente |
| HU-07/10/11/14 dependen de detalle, bandeja, estados o reintento posteriores | Preparación técnica anticipada explícita; no aceptar automáticamente HU-17/18/19/25 |
| Desarrollo local frente a Blob real HU-09 CA02 | Azurite permite avanzar; HU-09 sigue parcial sin prueba cloud salvo cambio de criterio aprobado |
| Cuatro campos HU-10 frente a context genérico y dos entradas del montaje | Cuatro controles identificados y persistencia diferenciada; precisión física propuesta |
| Modelo no define todos los metadatos, dominios y restricciones | Completar tamaño/nombre/extracción, UNIQUE/CHECK y políticas antes de HU-02; FK sola no valida rol supervisor |
| Administración y resultado del montaje incompletos | Añadir selectores/guardar, código/fecha, contexto y explicación del score en mismas vistas |
| Servicio de errores aparte acta 2 frente a Analysis Service gráfico | Módulo interno con responsabilidad separada; no requiere microservicio |
| BPMN final abrevia persistencia inicial como validar entrada y crear análisis | Exigir commit antes de red según textos y recuperación; abreviación no elimina requisito |
| Acta 4 condiciona desarrollo a decisión Feria | Falta evidencia de cierre; registrar pendiente administrativo, sin añadir realidad aumentada |
| Documentos no consideran retiro cercano Phi | Validar continuidad del despliegue antes de HU-12; cambio de modelo requiere decisión del equipo |

### B3. Pantallas y concordancia inicial

Los montajes incrustados muestran ocho vistas desktop. Barra lateral con Inicio, Bandeja, Nuevo análisis, Historial, Supervisión y Administración; Procesamiento y Resultado pertenecen al flujo. Menú ilustrativo no demuestra permisos. Los valores 12/18/9, 82/100 y métricas son ficticios del prototipo, como reconoce la Memoria.

| Vista y HU | Elementos observados | Modificación mínima o comprobación necesaria |
|---|---|---|
| Inicio; 03/06 | Correo, contraseña, Ingresar | Obligatorios, espera/error genérico, rutas protegidas y navegación por rol |
| Bandeja; 06/11/14/15; luego 19/20 | Contadores, búsqueda, filtro/orden, código/prioridad/contenido/asignado/estado | Fecha/hora, score si aparece aquí, detalle, vacío/error; sin prioridad definitiva si no existe salida válida |
| Nuevo análisis; 06–10 | Pestañas Texto/Enlace/Archivo-imagen, textarea, contexto en dos entradas, Solicitar análisis | URL/error/texto manual, archivo/tipo/tamaño/estado, cuatro campos contexto y bloqueo de doble envío |
| Procesamiento; 06/11–13; luego 17/18 | Código y cinco pasos con colores | Estado real, PENDING/FAILED y reintento; no prometer continuidad al cerrar navegador sin ejecución durable demostrada |
| Resultado; 06/11/14/15; luego 16/21–24 | Alta, 82/100, explicación, indicadores, Confirmar/Ajustar/Descartar | Código/fecha, contexto, score rotulado como priorización y estado sin resultado. Revisión humana sigue pendiente hasta sus HU |
| Historial; 06/11; luego 25 | Fecha/actor/evento/detalle y AN-1043 | Fecha completa, origen humano/automático y acceso autorizado; identificación mínima no completa historial |
| Supervisión; 06; luego 24/26/27 | Contadores operativos y asignar/reasignar/revisar | Equipo desde backend, estados operativos separados de IA, acciones reales |
| Administración; 04/05/06; luego 28/29 | Usuarios/roles/supervisor/estado, métricas y auditoría | Selectores de rol/supervisor y guardar con errores; no métricas fijas |

Reutilizar layout, menú por permisos, campos con errores, tabla adaptable, botones ocupados, badge de prioridad, score etiquetado y bloque de contexto. No hacen falta pantallas mayores adicionales. Propuesta de verificación responsive: 360/390 px y escritorio 1280/1440, teclado y scroll de tablas; son tamaños de prueba sugeridos, no umbrales originales del backlog.

### B4. Revisión de TP1 User Flow Connector v3

Se leyeron completos README.md, manifest.json, code.js y ui.html de C:\Users\PC\Desktop\TP1_UserFlow_Figma_Plugin_v3. Esta carpeta contiene código de un plugin Figma que conecta frames existentes; no contiene los diseños de esos frames ni una exportación .fig. No es código frontend/backend de la aplicación y no modifica el diagnóstico de ausencia de implementación en TESIS APLICACION.

El README pide seleccionar ocho pantallas Desktop 1440×1024 existentes. code.js escanea frames, propone correspondencias por texto, clona los seleccionados, elimina reactions heredadas y crea navegación entre Login, Bandeja, Nuevo análisis, Procesamiento, Resultado e Historial. Supervisión y Administración son opcionales en la construcción. La transición de Procesamiento a Resultado ocurre con AFTER_TIMEOUT de 1.2 segundos. No hay llamada PLN, persistencia, autenticación ni validación de contenido; manifest declara networkAccess sin dominios permitidos. Es simulación explícita de navegación de prototipo, no implementación de HU-03/07/12–15.

El selector Mobile de ui.html filtra frames ya existentes con ancho menor de 700; Desktop filtra ancho mayor o igual. El modo mobile de build solo cambia nombre de página y distribución de clones (cuatro columnas frente a tres). No cambia tamaños ni transforma los diseños desktop en responsive. Por ello no acredita que existan las ocho vistas móviles. No se ejecutó el plugin ni se accedió a un archivo Figma vivo; falta el diseño/exportación o acceso al prototipo para verificar sus frames, permisos y reacciones reales. Puede conservarse como herramienta de exposición del diseño, rotulada como tal; no reutilizar el timeout fijo como lógica de la aplicación.

Diferencia adicional a registrar: el plugin conecta textos detectados heurísticamente y reporta controles no encontrados; un resultado build exitoso puede tener conexiones pendientes. No usar ese mensaje como evidencia de cobertura funcional. Este informe no modificó los cuatro archivos del plugin.

## C. Evaluación tecnológica

### C1. Stack y herramientas

El stack propuesto cubre las HU: React reutiliza vistas, FastAPI centraliza reglas y proveedores, PostgreSQL asegura relaciones y Blob separa binarios. La mayor dificultad está en permisos por recurso/equipo, extracción e integración generativa. Mantener API REST independiente y frontend estático permite desplegar en Static Web Apps y App Service sin introducir Azure Functions. El dev server React no es el servidor productivo.

Las herramientas siguientes son recomendaciones técnicas; la funcionalidad que resuelven es necesaria donde indican los CA, pero su marca no es requisito del backlog.

| Herramienta | Problema y HU | Complejidad | Momento / indispensabilidad | Despliegue |
|---|---|---|---|---|
| Vite | Arranque y build React, 01/06 | Baja | Desde 01; se necesita build reproducible, Vite recomendado | Genera estáticos; sin servicio adicional. [Guía](https://vite.dev/guide/) |
| TypeScript | Contratos roles/prioridad/score, 03–15 | Media por aprendizaje | Recomendado desde inicio; no obligatorio por CA | Se compila, no agrega servicio |
| React Router | Rutas y navegación, 03/06/10/11/14 | Baja | Desde login; equivalente válido | Requiere fallback SPA en hosting |
| SQLAlchemy + psycopg | Transacciones/repositorios, 02–15 | Media | Desde 02 recomendado; SQL parametrizado es alternativa | Mismo PostgreSQL local/cloud, pool y TLS configurables. [SQLAlchemy](https://docs.sqlalchemy.org/en/20/intro.html) |
| Alembic | Esquema reproducible y evolutivo, 02 y posteriores | Media | Desde 02; migración o script reproducible obligatorio, marca opcional | Ejecutar migración controlada una vez por despliegue. [Alembic](https://alembic.sqlalchemy.org/en/latest/) |
| Pydantic/settings | Entradas, configuración y contrato, 01/03/07–13 | Baja en FastAPI | Desde inicio; validación backend obligatoria | Misma validación y configuración por entorno. [Modo estricto](https://docs.pydantic.dev/latest/concepts/strict_mode/) |
| pytest + cliente HTTP | Permisos, reglas, BD y contrato, 02–15 | Media en fixtures | Desde 02; evidencia reproducible necesaria | Solo desarrollo/CI; pruebas cloud separadas |
| Playwright | Recorridos, móvil y doble clic, 03–15/30 | Media | Desde primer recorrido 03/07; automatizar flujo crítico | Navegadores de CI, no servicio productivo |
| SDK Azure Blob + Azurite | API de objetos local, 02 CA03 y 09 | Media | Antes 09; emulador opcional, Blob real requerido por CA02 | Cambiar configuración/identidad y probar cloud |
| Cliente HTTP acotado | Fuentes y proveedor, 08/12 | Media por SSRF/timeouts | Antes 08; una biblioteca encapsulada | Red/proxy/certificados configurables |
| pypdf/python-docx/Pillow | Extraer documentos e inspeccionar imagen, 09 | Media por límites/errores | Propuesta a probar con muestras, antes 09 | Dependencias empaquetadas sin OCR cloud obligatorio |
| OCR local o Azure Document Intelligence | Imágenes y escaneos, 09 | Alta | Diferible: HU admite informar ausencia/fallo; si se promete OCR, demostrarlo | Binario local o credenciales/costo adicionales |
| Docker Compose | Igualar PostgreSQL/Azurite entre PCs, 01/02/09 | Media en Windows | Opcional, instalación nativa documentada válida | No obliga a contenedores productivos; verificar licencia de distribución |
| Argon2id y biblioteca JWT mantenida | Hash y token, 03/04 | Media | Desde 03; seguridad sí indispensable | Firma solo backend, rotación y HTTPS. [FastAPI](https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/) |
| Lint/format y GitHub Actions | Consistencia y checks, 01+ | Baja | Recomendados desde primer incremento | Build/tests sin secretos productivos en PR |

No agregar entrenamiento, PyTorch, notebooks, base vectorial, RAG, agentes, colas, Redis, Kubernetes o microservicios para estas HU. La bibliografía ML no obliga a instalar esas herramientas. Versiones compatibles y lockfiles se fijarán al aprobar HU-01; no se inspeccionaron todavía las instalaciones de desarrollo de ambas PCs.

### C2. Desarrollo local y costos

Modo local: React y FastAPI separados, PostgreSQL real local, Azurite para objetos, secretos fuera de Git y proveedor PLN simulado solo por configuración explícita de desarrollo. Modo real: mismo backend local con Foundry y conectividad. Nunca activar un fake silenciosamente cuando falla la conexión real.

Azurite es un emulador oficial gratuito y tiene diferencias con Azure Storage. Permite ensayar código, no acreditar cuenta/permisos ni CA02 cloud de HU-09. [Documentación](https://learn.microsoft.com/en-us/azure/storage/common/storage-use-azurite).

| Dependencia | Recurso y condición | Qué presupuestar o verificar |
|---|---|---|
| Foundry/Phi | Suscripción, recurso/proyecto, modelo exacto desplegado, endpoint y permisos | Oferta/región/versión, cuota TPM/RPM o capacidad, créditos elegibles, latencia y retiro |
| Blob real | Cuenta/contenedor privados, acceso desde backend | Capacidad, operaciones, transferencia y retención; no requiere contratar App Service para probarlo |
| App Service | Plan/runtime Python y comando de arranque | Cómputo del plan; no presumir gratuidad o costo cero por detener app |
| PostgreSQL administrado | Servidor/base, TLS y red | Cómputo, almacenamiento, backup y límites |
| Static Web Apps | Build, rutas y comunicación API | Plan/límites adecuados; no asumir que nivel gratuito cubre todo |
| Key Vault | Identidad y permisos al desplegar | Operaciones/plan; local usa secretos fuera del código |
| Monitor/App Insights | Telemetría y retención | Ingesta/retención; excluir noticias y secretos de logs |
| OCR si se elige | Motor o servicio independiente | Binarios/idioma o tarifa por páginas/transacciones |

El equipo confirmó que aún no tiene suscripción. No se crearon recursos ni se consumieron inferencias. No hay evidencia para cotizar una cifra total. Estimar por región, moneda, SKU, horas, casos, tokens entrada/salida, almacenamiento/operaciones y retención. Para oferta por tokens: casos × (tokens de entrada × tarifa de entrada + tokens de salida × tarifa de salida), en las unidades publicadas; para cómputo, horas/capacidad. Presupuestos/alertas más límites de aplicación y revisión de recursos. [Calculadora oficial](https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/pricing-calculator), [costos App Service](https://learn.microsoft.com/en-us/azure/app-service/overview-manage-costs).

### C3. Condiciones de integración HU-12 a HU-15

Foundry requiere acceso y permisos apropiados; catálogo público no demuestra cuota o elegibilidad de suscripción. Verificar oferta, región y modalidad del modelo exacto; conservar nombre/versión del modelo separado del nombre de deployment. No asumir que soporta salida estructurada estricta: validar JSON en backend igualmente. [Despliegue](https://learn.microsoft.com/en-us/azure/foundry/foundry-models/how-to/deploy-foundry-models), [regiones](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/models-sold-directly-by-azure-region-availability?pivots=standard).

El catálogo distingue API serverless y cómputo administrado, con facturación y cuotas diferentes; elegir solo tras revisar acceso. No provisionar GPU como requisito inicial. [Modalidades](https://learn.microsoft.com/en-us/azure/foundry/concepts/deployments-overview).

La tarjeta Microsoft describe Phi-4-mini-instruct como modelo textual multilingüe 3.8B y contexto de hasta 128K. Esto no garantiza límite del endpoint ni calidad periodística o JSON perfecto. JPG/PNG requieren texto extraído o estado sin texto; no son entrada visual nativa de este modelo. [Tarjeta oficial](https://huggingface.co/microsoft/Phi-4-mini-instruct).

Para aceptar HU-12 se necesita invocación real correlacionada a caso persistido, modelo/prompt registrados, fallo externo controlado y navegador sin claves privadas. HU-13 valida y conserva resultado sin corregir arbitrariamente valores inválidos. HU-14/15 presentan los mismos datos reales guardados en detalle/listado. Fixtures sirven para desarrollar y probar 13–15; no prueban integración real. El calendario de retiro del 17/01/2027 obliga a verificar continuidad. No se sustituyó Phi; una alternativa futura necesita consulta y evaluación del equipo.

## D. Arquitectura de implementación

### D1. Organización propuesta

~~~text
TESIS APLICACION/
  Contexto/                 originales sin cambios
  frontend/
    src/app/                rutas, sesión y layout
    src/features/           auth, administración, contenido, análisis
    src/components/         controles compartidos
    src/api/                cliente y contratos
    tests/                  componentes y formularios
  backend/
    app/main.py             composición
    app/api/routers/        auth, users, contents, analyses
    app/core/               configuración, seguridad y errores
    app/schemas/            contratos de entrada/salida
    app/models/             entidades ORM
    app/services/           reglas, permisos y orquestación
    app/repositories/       consultas y persistencia
    app/integrations/       foundry, blob, extracción y URL
    migrations/             esquema versionado
    tests/                  unidad e integración
  tests/e2e/                recorridos del producto completo
  docs/                     decisiones, trazabilidad y evidencias
  .gitignore
  README.md
~~~

Es propuesta: solo se creó docs para el informe. Un monorepo facilita revisión entre dos estudiantes; tests por componente y E2E comunes evitan duplicación. Crear módulos cuando los necesitan las historias; no llenar repositorio de servicios vacíos. El servicio de errores solicitado por acta 2 tiene responsabilidad propia dentro del backend, sin despliegue separado.

~~~mermaid
flowchart LR
  U[Usuario] --> R[React responsive]
  R --> A[FastAPI y autorización]
  A --> S[Servicios de contenido y análisis]
  S --> DB[(PostgreSQL)]
  S --> B[Gateway de archivos]
  B --> ST[Azurite local o Blob real privado]
  S --> X[Extracción de texto y URL]
  S --> F[Adaptador Foundry]
  F --> P[Microsoft Foundry Phi]
  S --> E[Errores y auditoría]
  E --> DB
~~~

Routers validan transporte; services aplican permisos y reglas; repositories gestionan persistencia. El adapter recibe texto y devuelve respuesta o error tipado; no conoce React ni escribe directamente BD. El orquestador valida/persiste. Prioritization Service normaliza contrato, no inventa score factual ni umbrales no aprobados.

Primero commit de contenido/análisis; luego extracción/red fuera de transacción larga; al retornar, validación y persistencia atómica de salida e indicadores. Falla mantiene caso y estado PENDING/FAILED. Nunca reemplazar la salida original mediante revisión humana.

### D2. Modelo y migraciones

El gráfico tiene ocho entidades. Mantener sus nombres evita confundir menciones genéricas a indicators o assignments con tablas nuevas. HU-02 necesita el esquema completo de estas relaciones aunque las funcionalidades de feedback lleguen después.

| Entidad | Diseño fuente | Precisión física propuesta |
|---|---|---|
| users | UUID, email, password_hash, role, supervisor_id, is_active y fechas | Email normalizado único; tres roles; FK autorreferente. Validación de roles del vínculo y cambios de rol en transacción; FK sola no basta |
| contents | Autor, tipo, raw_text, source_url, storage_uri, mime_type, context, fecha | Separar texto original/extraído si difieren; cuatro campos contexto nullable; nombre original, tamaño y estado de extracción; sin binarios ni SAS temporal persistido |
| analyses | UUID, code, idempotency_key, content_id, requested_by, assigned_to, request_status, review_status, prioridad, score, explicación, modelo, prompt y fechas | UNIQUE código y clave de operación; FK; CHECK score 0–100 y nivel permitido cuando no nulos; timestamps UTC; resultado nullable hasta validación |
| risk_indicators | FK analysis_id, tipo, severidad, evidencia, fecha | Guardado atómico junto al resultado; lista vacía válida; tipos/severidades por contrato acordado |
| analysis_assignments | FKs análisis/asignador/destino, inicio/fin | Historia sin borrado y una asignación vigente; sincronizar assigned_to en la misma transacción |
| feedbacks | FKs análisis/autor, versión, decisión, prioridad corregida, evaluación/corrección de explicación, comentario y fecha | Append-only; versión única por análisis; campos obligatorios según acción; salida original sin UPDATE |
| feedback_responses | Feedback/responder, respuesta y fecha | Relación de respuesta y ámbito autorizado |
| audit_logs | Usuario opcional, entidad/ID, acción, details JSONB y fecha | Datos permitidos sin secretos; escritura por servicios. ID polimórfico de entidad no garantiza todas las FK |

El gráfico contempla una referencia de archivo en contents. No inferir múltiples adjuntos por caso: una tabla de adjuntos solo sería necesaria si esa cardinalidad se confirma. Cuatro campos de contexto y metadatos adicionales son precisiones de implementación para requisitos existentes, no nuevas funciones.

No hay umbrales de relación prioridad-score aprobados. Validar dominios sin recalcular prioridad o clipear score. Para entero estricto rechazar booleanos, decimales, cadenas numéricas y null como score final. Lista indicators vacía es distinta de campo ausente. No truncar entrada por tokens silenciosamente; configurar límite y explicación o acordar estrategia de segmentación antes.

Alembic o scripts versionados deben crear BD vacía de forma reproducible, con PK/FK, UNIQUE/CHECK y datos iniciales controlados. Probar contra PostgreSQL, no sustituirlo por SQLite y asumir equivalencia. Revisar migraciones generadas y ejecutarlas como paso controlado de despliegue, sin que cada instancia productiva compita por alterar esquema.

### D3. Sesión y permisos

Hash Argon2id; JWT corto con firma, algoritmo permitido y expiración verificados. Consultar estado activo y rol vigente de BD en operaciones protegidas para que HU-04 no deje permisos antiguos hasta expirar token. Propuesta simple: access token en memoria de SPA y reautenticación al expirar; si se eligen cookies HttpOnly/Secure, diseñar CSRF y SameSite/CORS según dominios. No guardar claves del proveedor o hashes en respuestas.

| Operación | Verificador | Supervisor/Editor | Administrador |
|---|---|---|---|
| Login e identidad propia | Sí | Sí | Sí |
| Cambiar rol/supervisor | No | No | Sí |
| Registrar fuente/contexto | Según HU-07–10 | No inferir privilegio adicional | No inferir privilegio editorial |
| Consultar caso/archivo | Propio o asignado según política | Equipo permitido | No inferir lectura editorial global |
| Revisión/feedback | HU-22–24 y caso permitido | Responder según HU-24 y equipo | No inferir decisión editorial |
| Asignar/supervisar | No | HU-26/27 y equipo | Jerarquía de cuentas, no asignación editorial automática |
| Auditoría/métricas globales | No | No | HU-28/29 |

Autor viene de sesión, nunca de un user_id confiado del navegador. Comprobar recurso además de rol para impedir IDOR. Precisar si el propietario conserva acceso tras reasignación y si cambiar supervisor transfiere acceso histórico; preservar los análisis no resuelve por sí solo esa política. No añadir multitenancy sin requisito: si se alojan varias organizaciones, acordar frontera organizacional antes de cerrar autorizaciones.

HU-04 exige consultar y cambiar roles, no crear cuentas, invitaciones o recuperación de contraseña. Preparar cuentas iniciales de prueba con carga controlada documentada. Para cambiar a un supervisor de rol, impedir jerarquías inválidas o resolverlas de forma explícita en transacción, sin borrar casos.

### D4. APIs propuestas

Prefijo /api/v1 salvo health. Son propuestas, no rutas existentes.

| Área | Endpoints | HU y condiciones |
|---|---|---|
| Salud | GET /health | 01, sin secretos ni datos de casos |
| Sesión | POST /auth/login; GET /auth/me | 03, error genérico, identidad sin hash |
| Usuarios | GET /users; PATCH /users/{id}/role; PUT /users/{id}/supervisor | 04/05, admin, roles elegibles y auditoría |
| Entrada | POST /contents; GET /contents/{id} | 07/08/10, texto/URL/contexto; crear contenido y análisis juntos; idempotencia |
| Archivo | POST y GET /contents/{id}/attachment | 09, autorización de caso, tipo/tamaño y Blob privado |
| Consulta | GET /analyses/{id}; GET /analyses | Detalle mínimo desde 07/10; código/fecha 11, coherencia 14/15; no completa contadores/filtros de 19/20 |
| Ejecución | POST /analyses/{id}/process; POST /analyses/{id}/retry | 12 y preparación para 11/18, estado y concurrencia persistidos |

Para archivo inicial, POST contents puede crear una fuente FILE sin texto seguida de carga; eso no permite texto vacío en tipo TEXT. Si la carga falla, fuente pendiente de adjunto visible y procesamiento impedido. Puede elegirse multipart único en lugar de dos pasos antes de implementar; no hacen falta ambas variantes.

Errores con código estable, mensaje público, campos inválidos y correlation_id. 401 sin sesión, 403 por rol, 404 para recurso no visible según política, 409 conflicto/concurrencia, 422 entradas, 413 tamaño, 415 tipo y 502/503/504 para fallas externas cuando proceda. Estado del caso permite recuperar después de timeout del navegador; no se borra el caso porque una petición HTTP falló. No exponer stack trace, secretos o respuesta cruda del proveedor.

### D5. Adaptador, contrato y estados

Contrato de Memoria 3.2: priority_level LOW/MEDIUM/HIGH; priority_score entero 0–100; indicators con tipo/severidad/evidencia; explanation; model_name; prompt_version; request_status. El adaptador desacopla transporte; backend valida antes de aceptar salida. Modelo/prompt provienen de configuración/ejecución confiable, no de una afirmación del LLM. request_status lo controla el orquestador; el modelo no puede autodeclararse PERSISTED. Falta de campo requerido o valor inválido deja error recuperable, no resultado validado.

Estados HU-17: RECEIVED → NORMALIZING → REQUESTED → VALIDATED → PERSISTED; PENDING/FAILED en fallas. VALIDATED implica contrato aceptado; PERSISTED requiere commit de resultado e indicadores. Registrar transiciones/tiempos desde preparar HU-12 aunque HU-17 se acepte después. review_status editorial separado: Nuevo, Sin asignar, En revisión, Observado o Revisado no equivalen a estados técnicos. Acordar transiciones operativas antes de HU-26/27; no asumir que cualquier comentario vuelve Observado al caso.

Primer diseño de ejecución: petición acotada con estado en BD y consultas de estado independientes, sin colas. Un reintento permitido adquiere marca de ejecución atómica antes de red, conserva ID/código y no duplica resultado. No mantener bloqueo/transacción durante toda la llamada externa. Un proceso caído puede dejar REQUESTED: identificar intentos interrumpidos y permitir recuperación controlada. Tareas en memoria no garantizan durabilidad; no prometer continuidad al cerrar pestaña hasta demostrarla. Si latencia/volumen exige worker durable, justificarlo luego mediante prueba, no incorporarlo por anticipado.

### D6. Archivos, URL y seguridad

Guardar blobs privados con nombre interno UUID y metadatos en PostgreSQL. Validar extensión permitida, firma real/MIME, tamaño por streaming, límites de páginas/píxeles y expansión ZIP de DOCX. No ejecutar macros ni contenido activo; representar texto extraído sin HTML confiable. PDF cifrado/escaneado o imagen sin OCR produce estado explícito. Acotar CPU/tiempo/memoria; considerar proceso aislado si las pruebas de parser lo requieren. Tipo/tamaño son obligatorios; antivirus concreto no está impuesto por CA y se evalúa antes de exposición pública. [OWASP cargas](https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html).

Blob y BD no comparten transacción: nombre único y compensación si falla commit; no confirmar éxito con metadato/objeto ausente. Probar caída de Storage, rollback y objetos huérfanos. Persistir identificador estable del blob, no SAS temporal. Descargar mediante backend autorizado o SAS breve tras comprobar acceso.

Para enlaces solo HTTP/HTTPS público. Rechazar credenciales en URL y destinos privados/reservados/loopback/link-local/metadatos, IPv4/IPv6; controlar puertos. Validar DNS y destino efectivo sin ventana de rebinding. Desactivar redirección automática o revalidar cada salto con límite. Acotar timeout, bytes, descompresión y tipos admitidos; no ejecutar JavaScript ni usar cookies del usuario. Falla conserva URL y ofrece texto manual. No bloquear toda extracción para eludir HU-08. [OWASP SSRF](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html).

El texto analizado es dato no confiable, separado de instrucciones del prompt. No otorgar herramientas/navegación al modelo. Validar salida y límites; esquema válido no demuestra factualidad. Verificar que evidencia sea fragmento del texto puede incorporarse como precisión de contrato acordada, sin atribuir al modelo verificación externa.

### D7. Configuración, pruebas y despliegue

.env ignorado y .env.example sin credenciales. Variables propuestas: DATABASE_URL, JWT_SECRET, CORS_ORIGINS, STORAGE_BACKEND, AZURE_STORAGE_CONNECTION_STRING, BLOB_CONTAINER, MAX_UPLOAD_BYTES, FETCH_TIMEOUT_SECONDS, PLN_PROVIDER, FOUNDRY_ENDPOINT, FOUNDRY_DEPLOYMENT, FOUNDRY_MODEL_NAME, FOUNDRY_API_KEY, PROMPT_VERSION y PLN_TIMEOUT_SECONDS. Elegir clave o identidad según oferta, no exigir ambas. Frontend solo recibe URL pública de API. Secretos Foundry obligatorios únicamente en modo real; simulación visible y no permitida como fallback productivo.

Tests backend por servicio/permiso/contrato, integración PostgreSQL y objetos, componentes de formularios y E2E críticos. Fixtures se etiquetan sintéticas y pruebas reales de proveedor se ejecutan separadamente con presupuesto. Cada prueba debe apuntar a HU-XX/CAxx o escenario, con esperado, observado y evidencia. No hay pruebas de producto ejecutadas en esta revisión, porque no hay aplicación.

Preparar URLs configurables, timestamps UTC y zona explícita en UI, CORS concreto, HTTPS/TLS, lockfiles, migraciones y logs sin texto sensible. Al desplegar: build estático y fallback SPA, arranque FastAPI, TLS/red PostgreSQL, permisos de Storage, Key Vault/identidad, health check, límites HTTP y backups con ensayo en pruebas. Telemetría minimizada; no enviar noticias/contraseñas/tokens automáticamente. No persistir adjuntos en disco efímero de App Service. Estas medidas permiten evolucionar a Azure cambiando configuración y operativa sin reescribir el dominio.

## E. Análisis de las treinta historias

Fuente funcional: HU_TP1_30_Historias_Usuario.docx. Los nombres, sprints y SP son exactos del documento. La síntesis no reemplaza los CA ni los 93 escenarios completos del anexo 1. Las dependencias y complejidades son evaluación técnica de este informe. Los números abreviados remiten a HU con el mismo identificador original.

### E1. Sprint 1 — 48 SP

| ID y nombre exacto | Síntesis funcional | Dependencias | Complejidad | SP |
|---|---|---|---|---|
| HU-01 Estructura inicial del proyecto | Separar React/FastAPI/docs; instalación y configuración seguras, inicio real. | Ninguna | Baja | 3 |
| HU-02 Persistencia relacional del sistema | Esquema de usuarios/contenidos/análisis/indicadores/asignaciones/feedback/auditoría; relaciones y objetos reproducibles. | 01 | Alta | 8 |
| HU-03 Inicio de sesión por roles | Login correo/contraseña, token o sesión, errores genéricos y acceso por rol. | 01–02 | Media | 5 |
| HU-04 Administración de usuarios y roles | Administrador consulta usuarios, cambia tres roles y audita; deniega no autorizados. | 02–03 | Media | 5 |
| HU-05 Relación supervisor–verificador | Vincular supervisor válido a verificador y cambiarlo conservando análisis. | 02–04 | Media | 5 |
| HU-06 Interfaz web adaptable | Ocho vistas adaptables, controles accesibles, tablas y navegación operables. | 01/03–05; aceptación transversal con vistas/acciones posteriores | Media (riesgo transversal alto) | 5 |
| HU-07 Ingreso de contenido textual | Registrar texto no vacío, ligado al usuario, confirmación/caso y prevención de duplicados. | 02/03/06; preparar identidad y estados | Media | 3 |
| HU-08 Registro de enlaces como fuente | URL HTTP/HTTPS original, texto recuperable y fallback manual al fallar. | 07 y extracción segura | Alta | 3 |
| HU-09 Adjuntos documentales e imágenes | PDF/DOCX/JPG/PNG bajo límite, Blob real/metadatos y extracción o estado sin texto. | 02/07–08; Blob real para CA02 | Alta | 8 |
| HU-10 Registro de contexto del contenido | Origen/autor/canal/motivo opcionales, persistidos y visibles en detalle. | 07–09 y detalle | Media | 3 |

### E2. Sprint 2 — 50 SP

| ID y nombre exacto | Síntesis funcional | Dependencias | Complejidad | SP |
|---|---|---|---|---|
| HU-11 Identificación única de análisis | Código único/fecha automática, consulta y conservación al reintentar. | 02/07/10; listado y reintento preparatorios | Media | 3 |
| HU-12 Integración de PLN mediante backend | Adaptador backend invoca Foundry/Phi, protege claves, registra modelo/prompt y distingue fallo. | 07/10/11 y acceso Foundry | Alta | 8 |
| HU-13 Normalización de respuesta del PLN | Enum y entero 0–100, contrato completo, rechazo de inválidas y error recuperable. | 12 y contrato | Media | 5 |
| HU-14 Presentación de prioridad del caso | Una prioridad Alta/Media/Baja validada, coherente en resultado/bandeja y sin veredicto factual. | 12–13 y listado mínimo | Media | 3 |
| HU-15 Visualización de score de priorización | Score almacenado 0–100, significado explícito y ausencia de número final en pendiente. | 12–14 | Baja | 3 |
| HU-16 Indicadores y explicación del análisis | Explicación y tipo/severidad/evidencia recibidos; lista vacía explícita, ayuda sujeta a revisión humana. | 13–15 y contrato de indicadores | Media | 5 |
| HU-17 Estados de procesamiento del análisis | Persistir RECEIVED/NORMALIZING/REQUESTED/VALIDATED/PERSISTED; informar avance y PENDING/FAILED al fallar. | 11–13; estados preparados antes para integración | Media | 5 |
| HU-18 Recuperación de errores y reintentos | Aviso de red/timeout, conservar contenido/ID, reintentar mismo caso sin duplicados ni concurrencia. | 11–13/17; reintento mínimo preparado antes para 11 | Alta | 8 |
| HU-19 Bandeja priorizada con contadores | Listado autorizado y contadores Alta/Media/Baja sobre resultados válidos con igual alcance; acceso al detalle. | 03/11/13–15/17; listado mínimo previo para 14 | Media | 5 |
| HU-20 Búsqueda, filtros y orden de la bandeja | Buscar código/término, filtrar prioridad/estado y ordenar columnas; vacío explícito y permisos respetados. | 19 y permisos por recurso | Media | 5 |

### E3. Sprint 3 — 59 SP

| ID y nombre exacto | Síntesis funcional | Dependencias | Complejidad | SP |
|---|---|---|---|---|
| HU-21 Consulta del resultado automático original | Detalle de salida automática original no editable, observaciones separadas y acceso autorizado incluso tras correcciones. | 13–16 y ámbito autorizado | Media | 5 |
| HU-22 Decisión humana sobre la recomendación | Confirmar/Ajustar/Descartar; corrección y justificación, autor/fecha, prioridad requerida sin sobrescribir original. | 21 y preservación de original | Media | 5 |
| HU-23 Corrección de la explicación automática | Evaluar explicación adecuada o corregir con texto requerido; conservar original y consulta posterior con autor/fecha. | 16/21–22 | Media | 5 |
| HU-24 Feedback sucesivo y respuestas del supervisor | Varias observaciones append-only, autor/fecha, respuesta supervisor enlazada y secuencia visible con permisos. | 05/21–23 y ámbito del equipo | Alta | 8 |
| HU-25 Historial de revisiones y modificaciones | Eventos de revisión/corrección/feedback/asignación con responsable/fecha; conservar eventos y distinguir automático/humano. | 21–24 y eventos de asignación; preparación de 26 | Alta | 8 |
| HU-26 Asignación y reasignación de análisis | Supervisor asigna sin responsable o reasigna dentro de su equipo; conserva análisis e historia con actor/destino/fecha. | 05/11/21 y política de equipo | Alta | 5 |
| HU-27 Panel operativo de supervisión | Panel Sin asignar/En revisión/Observados; recuentos/listas del equipo y estados operativos distintos de técnicos. | 24/26 y estados operativos acordados | Media | 5 |
| HU-28 Registro de auditoría de acciones | Autenticación/decisiones/asignaciones auditadas con recurso/actor/fecha; consulta admin ordenada sin secretos ni edición. | 03–05/12/22–27; escritura de eventos preparada desde sus HU | Media | 5 |
| HU-29 Métricas operativas y estado de usuarios | Métricas desde backend/datos reales y estado activo/inactivo si disponible; ceros sin actividad y consulta solo admin. | 02/03/17/28 y datos reales | Media | 5 |
| HU-30 Validación del flujo con usuario final | Protocolo de tareas y consentimiento previo; resultado/observación/evidencia por tarea, vínculo HU/OE4 y datos minimizados. | 03–29, usuario final y consentimiento | Alta | 8 |

### E4. Consecuencias para las historias posteriores

HU-16 requiere mostrar evidencia del servicio y ausencia de indicadores sin inventarlos; no basta conservar campos de HU-13. HU-17/18 completan seguimiento y recuperación, aunque algunos mecanismos deban prepararse antes. HU-19 añade contadores coherentes al listado mínimo; HU-20 completa búsqueda/filtros/orden y pruebas de no exposición de otro equipo.

HU-21–25 requieren original automático preservado y actuaciones humanas separadas. Preparar tablas desde HU-02 evita una migración destructiva luego. Feedback sucesivo y respuestas enlazadas no son un campo de comentario sobrescribible. Para HU-25 se puede preparar esquema/eventos de asignación antes de aceptar HU-26; no declarar historia de asignación completa sin su UI/permisos.

HU-26/27 requieren definir ámbito del equipo y transiciones operativas; un contador no autoriza acceso al caso. HU-28 consolida consulta administrativa y eventos que debieron capturarse desde las historias anteriores. HU-29 usa datos reales y admite cero; el gráfico ya contempla is_active, pero la HU no exige por sí sola pantalla para activar/desactivar cuentas. HU-30 necesita usuario del segmento y consentimiento previo, protocolo/resultados/evidencias; no equivale a una demostración entre desarrolladores ni exige entrenar o certificar científicamente el modelo.


## F. Análisis exhaustivo de HU-01 a HU-15

### F0. Definición de DONE y evidencia

Una HU está DONE solo cuando todos sus CA y escenarios originales aplicables pasan en el entorno declarado, con lógica real, persistencia/permiso requeridos y prueba reproducible. El anexo 1 conserva texto exacto; las fichas siguientes añaden diseño y verificación sin sustituirlo. Para cada CA se propone un test T-HUxx-CAxx; para cada escenario, T-HUxx-Exx con los DADO/CUANDO/ENTONCES del anexo. Ejecutar ambos: los escenarios no cubren necesariamente todos los CA.

Paquete de aceptación propuesto: commit identificable, instalación desde limpio, configuración sin secretos, reporte con resultado esperado/observado por CA/E, datos de prueba, evidencia UI/API y BD/Blob si corresponde, fecha/autor/entorno y defectos pendientes. Para HU de UI, recorrido real escritorio/móvil de la parte entregada; revisión por el otro integrante. Ninguna captura aislada acredita persistencia o autorización.

Estados: funcional real (cumple y se demuestra); parcial (solo algunos CA); simulación explícita (fixtures, navegación Figma, fake PLN o emulación); pendiente (sin implementación); bloqueada externamente (falta recurso/acceso). Una parte puede ser real local y el cierre cloud seguir bloqueado. Hoy todas las HU están pendientes en aplicación; el plugin Figma solo aporta simulación de navegación. No se marca ninguna DONE.

Las dependencias indicadas son inferencias técnicas a partir de CA/RF/RNF, no relaciones formales declaradas por el DOCX. En todos los casos rigen autorización backend, errores seguros y pruebas negativas de D. Las fichas definen su evidencia adicional específica.

### F1. HU-01 Estructura inicial del proyecto

| Aspecto | Diseño y aceptación propuestos |
|---|---|
| Propósito | Base reproducible y mantenible para los dos desarrolladores |
| Previos / dependencias | Aprobación de este análisis; elegir versiones compatibles y verificar Git/Node/Python. No depende de otra HU |
| Frontend / backend | Esqueleto React con estado de funcionamiento; FastAPI con GET /health. No simular módulos de negocio |
| Entidades | Ninguna tabla necesaria para esta historia |
| Validaciones / permisos | Configuración requerida por modo; error de variable faltante sin secretos. Health sin datos privados |
| Tecnologías | React, FastAPI, Git, Vite recomendado; TypeScript opcional recomendado, settings |
| Dificultad / esfuerzo | Baja, 3 SP originales; integración de entornos puede aumentar esfuerzo |
| Riesgos | Versiones incompatibles, puertos o comandos específicos de una PC, secretos en Git |
| Viabilidad actual | Primera HU que puede comenzar tras aprobación; no requiere Azure |

Pruebas por criterio: CA01 inspeccionar separación frontend/backend/docs; CA02 instalar siguiendo README desde copia limpia; CA03 iniciar ambos y obtener respuesta real; CA04 revisar repositorio/build y arrancar con configuración externa. Ejecutar E1 arranque, E2 variable obligatoria ausente y E3 consulta de estructura.

Demostración: el otro integrante instala y arranca con la guía; abre frontend y health; elimina temporalmente una variable obligatoria del entorno de prueba y observa error seguro. Evidencia: comandos/resultados y commit sin secretos. DONE: cuatro CA y tres escenarios aprobados; carpetas vacías sin procesos funcionando no bastan.

### F2. HU-02 Persistencia relacional del sistema

| Aspecto | Diseño y aceptación propuestos |
|---|---|
| Propósito | Relaciones consistentes para casos y trazabilidad, incluido trabajo de sprints posteriores |
| Previos / dependencias | HU-01; PostgreSQL local, esquema de D y decisiones de dominios/cardinalidad |
| Frontend / backend | No exige pantalla. Modelos/repositorios y migración; no hace falta endpoint CRUD por cada tabla |
| Entidades | Las ocho del modelo: users, contents, analyses, risk_indicators, analysis_assignments, feedbacks, feedback_responses, audit_logs |
| Validaciones / permisos | PK/FK; integridad feedback/asignaciones; referencia de objetos sin binarios; cuenta BD con privilegios adecuados |
| Tecnologías | PostgreSQL, SQLAlchemy/psycopg, Alembic recomendados, pytest; Azurite para prueba local de referencia |
| Dificultad / esfuerzo | Alta, 8 SP; diseño transversal |
| Riesgos | Crear solo tablas de usuarios y posponer las relaciones viola CA01; FK ausentes, cascade que elimina historia |
| Viabilidad actual | Tras HU-01 y revisión de esquema; no necesita Azure para esquema reproducible |

Pruebas: CA01 aplicar migración y verificar las entidades/PK/FK; CA02 rechazar feedback y asignación con análisis inexistente, con rollback; CA03 adjunto real en almacenamiento de objetos de prueba y referencia/metadatos en PostgreSQL sin binario; CA04 construir BD vacía desde migración/script. E1 usuario/contenido/análisis/indicadores válidos; E2 feedback huérfano; E3 consulta de adjunto. Azurite se declara entorno emulado de objetos; HU-02 no exige por nombre un servicio cloud en CA03.

Demostración: migrar BD de prueba vacía, insertar cadena relacionada mediante fixture/script de demostración, intentar relación inválida y consultar storage_uri. No confundir esos datos de prueba con UI funcional de HU posteriores. Evidencia: versión de migración, consulta de restricciones, resultados positivos/negativos y metadato. DONE: esquema completo reproducible y todas las relaciones/escenarios comprobados; no requiere aún pantallas de feedback.

### F3. HU-03 Inicio de sesión por roles

| Aspecto | Diseño y aceptación propuestos |
|---|---|
| Propósito | Autenticar correo/contraseña y restringir funciones según rol |
| Previos / dependencias | HU-01/02; cuentas iniciales activas de tres roles con hashes, cargadas de forma controlada |
| Frontend | Inicio con obligatorios/errores/espera, sesión y rutas protegidas; destino permitido por rol |
| Backend | POST /auth/login, GET /auth/me; dependencias de autenticación/roles en endpoints y verificación de cuenta activa |
| Entidades | users; preparar audit_logs de acceso para requisitos transversales sin aceptar HU-28 |
| Validaciones / permisos | Email válido, no vacío; hash; cuenta activa; token expirado/firma/rol vigente; error de credenciales genérico |
| Tecnologías | React/router, FastAPI, Argon2id, JWT, Pydantic y pruebas HTTP/E2E |
| Dificultad / esfuerzo | Media, 5 SP |
| Riesgos | Solo esconder menú, confiar rol del cliente, hash inseguro, token desactualizado tras cambio de rol |
| Viabilidad actual | Tras HU-02; sin dependencia cloud. Acordar sesión/token y alta inicial |

Pruebas: CA01 errores de correo/contraseña requeridos; CA02 tres cuentas válidas obtienen token/sesión y cuenta inactiva es rechazada; CA03 correo inexistente y contraseña incorrecta devuelven mismo mensaje genérico; CA04 URL directa y API sin token/expirado/firma alterada se rechazan; CA05 cada rol navega a destino permitido. E1 acceso correcto, E2 contraseña incorrecta, E3 pantalla protegida sin sesión.

Demostración: ingresar con cada rol, mostrar ruta permitida y negar otra; abrir URL directa sin sesión e invocar endpoint protegido fuera de UI. Evidencia: E2E y respuestas HTTP sin hash/secretos. DONE: credenciales verificadas por BD/backend, permisos reales y cinco CA/tres escenarios; un login que solo navega como Figma no cumple.

### F4. HU-04 Administración de usuarios y roles

| Aspecto | Diseño y aceptación propuestos |
|---|---|
| Propósito | Administrador consulta usuarios y modifica uno de los tres roles |
| Previos / dependencias | HU-02/03; lista de cuentas; no confundir con requisito de crear usuarios |
| Frontend | Administración, tabla de usuarios/rol, selector permitido, guardar, confirmación y error |
| Backend | GET /users; PATCH /users/{id}/role; consulta de auditoría restringida o evidencia controlada de evento |
| Entidades | users, audit_logs; servicio conserva integridad de users.supervisor_id |
| Validaciones / permisos | Solo admin en backend; tres roles; usuario existente; permisos nuevos efectivos; no romper jerarquía |
| Tecnologías | React/FastAPI, PostgreSQL/ORM, validación y pruebas de RBAC |
| Dificultad / esfuerzo | Media, 5 SP |
| Riesgos | Claims antiguos permiten privilegios retirados; cambio deja un supervisor inválido; auditoría no atómica |
| Viabilidad actual | Tras HU-03; no requiere cloud |

Pruebas: CA01 lista real y rol actual; CA02 guardar cada rol permitido y recargar; CA03 llamada HTTP con rol no admin denegada aunque manipule UI; CA04 existe evento con actor/fecha/recurso/cambio sin secretos; CA05 verificador/supervisor no cambian permisos. E1 cambio válido con efecto real, E2 intento verificador, E3 rol desconocido rechazado sin alterar registro.

Demostración: admin cambia una cuenta de prueba, usuario observa permisos nuevos incluso con token previo según diseño; probar rol inventado y acceso de verificador; consultar evento. Evidencia: antes/después BD, rechazo HTTP y evento. DONE: todos los CA/E y persistencia/auditoría; edición del selector sin backend es parcial. La consulta global completa de auditoría sigue siendo HU-28.

### F5. HU-05 Relación supervisor–verificador

| Aspecto | Diseño y aceptación propuestos |
|---|---|
| Propósito | Administrador establece y cambia supervisor de un verificador sin perder casos |
| Previos / dependencias | HU-02/03/04; supervisor y verificador registrados; políticas de cambio de rol |
| Frontend | En Administración, selector de supervisores elegibles, supervisor vigente y guardar |
| Backend | PUT /users/{id}/supervisor y GET /users con vínculo vigente; selector filtrado sin sustituir validación server-side |
| Entidades | users.supervisor_id y audit_logs; analyses preservados |
| Validaciones / permisos | Solicitante admin; destino verificador; supervisor con rol Supervisor/Editor; existencia/no autorrelación; transacción |
| Tecnologías | React/FastAPI/PostgreSQL y pruebas de integridad/autorización |
| Dificultad / esfuerzo | Media, 5 SP |
| Riesgos | FK válida a rol incorrecto; reasignación borra/reasigna análisis sin requisito; acceso histórico ambiguo |
| Viabilidad actual | Tras HU-04; acordar alcance de consulta tras cambio, sin impedir preservar datos |

Pruebas: CA01 selector solo Supervisor/Editor; CA02 guardar vínculo y consultarlo tras recarga; CA03 enviar manualmente ID de otro rol es rechazado; CA04 cambiar a segundo supervisor y verificar IDs/contenido de casos anteriores intactos; CA05 negar operación a otros roles. E1 asignación válida, E2 incompatible y E3 cambio con análisis conservados. Un análisis de fixture sirve para comprobar conservación, sin declarar HU-07 implementada.

Demostración: asignar, recargar, cambiar y consultar supervisor; comparar número/IDs de análisis antes/después; intentar rol inválido. Evidencia: vínculo persistido y casos intactos, rechazo de permisos. DONE: cinco CA/tres escenarios, sin convertir esta relación de usuarios en asignación de casos de HU-26.

### F6. HU-06 Interfaz web adaptable

| Aspecto | Diseño y aceptación propuestos |
|---|---|
| Propósito | Acceso legible y operable a las ocho vistas desde escritorio y móvil |
| Previos / dependencias | HU-01/03–05 y diseño responsive; dependencias de aceptación con funciones posteriores de registro, bandeja, resultado, historial y supervisión |
| Frontend | Ocho vistas citadas, navegación adaptable, formularios, tablas con scroll o equivalentes, controles accesibles |
| Backend | Sin endpoint propio de responsive; usa APIs reales de cada acción que se demuestre |
| Entidades | Ninguna nueva; datos de los módulos correspondientes |
| Validaciones / permisos | Menú coherente por rol, acciones visibles y usables; backend conserva permisos |
| Tecnologías | React/CSS responsive/router, Playwright y prueba manual teclado/móvil |
| Dificultad / esfuerzo | Media en layout, alta como cierre transversal; 5 SP originales no incluyen construir todas las HU futuras |
| Riesgos | Aceptar solo login/admin; ocultar columnas/acciones; confundir modo Mobile del plugin con diseños existentes |
| Viabilidad actual | Puede prepararse desde inicio; cierre íntegro no comprometible para el sábado con todas las acciones futuras sin ampliar preparación |

Pruebas: CA01 revisar Inicio, Bandeja, Nuevo análisis, Procesamiento, Resultado, Historial, Supervisión y Administración en ambos tamaños; CA02 completar acciones esenciales sin superposición; CA03 acceder a todas las columnas/equivalentes y acciones de tabla; CA04 mantener navegación legible/coherente. E1 navegación y acciones desktop; E2 misma pantalla con acción principal móvil; E3 tabla ancha navegable. Captura no sustituye interacción.

Demostración: abrir ocho vistas con datos declarados, cambiar viewport y ejecutar acciones reales que se afirman disponibles. Fixtures visuales son válidos para trabajar layout, pero no acreditan acciones de negocio inexistentes. Evidencia: matriz ocho vistas × dos tamaños, controles y resultado de acciones, limitaciones explícitas. DONE: cuatro CA y tres escenarios completos. Antes de ello, declarar parcial; para mantener aceptación estricta no aceptar HU-07 después de una HU-06 parcial. La preparación de tareas futuras o precisión consensuada de esenciales debe resolverse con el equipo/profesor, sin alterar unilateralmente el backlog.

### F7. HU-07 Ingreso de contenido textual

| Aspecto | Diseño y aceptación propuestos |
|---|---|
| Propósito | Verificador registra texto real y crea caso trazable |
| Previos / dependencias | HU-02/03, layout de 06 para trabajo técnico; aceptación consecutiva exige cerrar 06 |
| Frontend | Nuevo análisis: textarea, enviar ocupado, error, confirmación y acceso al caso/continuación |
| Backend | POST /contents crea contenido+análisis en transacción; GET /analyses/{id} para comprobar persistencia; preparación mínima de estados/identidad |
| Entidades | contents, analyses y metadatos de autor/operación; auditoría preparatoria |
| Validaciones / permisos | Verificador autenticado, trim no vacío, longitud configurable, autor de sesión, idempotencia y restricción BD |
| Tecnologías | React, FastAPI/Pydantic, PostgreSQL; pruebas HTTP/BD/E2E |
| Dificultad / esfuerzo | Media, 3 SP originales |
| Riesgos | Bloqueo de botón insuficiente ante solicitudes concurrentes; caso existe solo en memoria; fingir resultado IA |
| Viabilidad actual | Buen primer incremento funcional local; depende del cierre formal de 06 si se exige secuencia estricta |

Pruebas: CA01 campo y acción invocan API; CA02 vacío/espacios se rechazan sin filas; CA03 autor autenticado correcto; CA04 confirmación con caso guardado y continuación real a estado recibido/pendiente, sin resultado PLN inventado; CA05 doble clic y dos solicitudes con misma clave producen un caso. E1 válido, E2 vacío/espacios y E3 envío repetido. La clave identifica una acción, no prohíbe registrar intencionalmente dos textos iguales.

Demostración: login, enviar texto, anotar referencia, recargar/reiniciar API y recuperarlo desde BD/detalle; enviar espacios; doble clic con conteo de filas. Evidencia: respuesta, fila y autor, IDs/conteo antes/después. DONE: cinco CA/tres E con persistencia duradera y continuidad honesta al procesamiento disponible; no exige integración de HU-12. Si la continuación exigida por profesor implica ejecutar IA ya, registrar dependencia adicional sin simularla.

### F8. HU-08 Registro de enlaces como fuente

| Aspecto | Diseño y aceptación propuestos |
|---|---|
| Propósito | Conservar enlace público y preparar texto recuperable o ingreso manual |
| Previos / dependencias | HU-07, cliente de recuperación seguro y muestras de URL públicas; conectividad |
| Frontend | Pestaña Enlace, campo URL, estado de extracción, error y textarea manual conservando URL |
| Backend | POST /contents con fuente URL; extracción encapsulada; consulta de caso/texto preparado |
| Entidades | contents.source_url, texto normalizado/extraído y estado; analyses vinculado |
| Validaciones / permisos | HTTP/HTTPS bien formados y públicos, SSRF de D6, permisos de autor, timeout/bytes/redirecciones |
| Tecnologías | React, FastAPI/Pydantic, cliente HTTP y parser HTML textual; pruebas de red controladas |
| Dificultad / esfuerzo | Alta por seguridad, 3 SP originales |
| Riesgos | SSRF/metadatos, paywall/robots/JS, DNS, parser recibe contenido enorme, duplicar caso al pasar a manual |
| Viabilidad actual | Local tras HU-07; no depende de Foundry ni de cuenta Azure |

Pruebas: CA01 HTTP y HTTPS válidos; CA02 URL original persiste; CA03 recuperar texto de fuente pública controlada/estable; CA04 timeout/403/HTML no extraíble ofrecen texto manual sin perder URL; CA05 URL malformada no inicia procesamiento. E1 enlace disponible, E2 malformado, E3 inaccesible. Añadir pruebas de IP privada/IPv6/metadata y redirección de público a privado con tráfico controlado, sin tocar servicios internos reales.

Demostración: URL pública de muestra entrega texto; malformada se rechaza; fuente inaccesible conserva enlace y permite texto manual en mismo caso. Evidencia: URL y texto/estado en BD, errores y tests SSRF. DONE: cinco CA/tres E; almacenar solo URL sin intento de preparación ni fallback manual es parcial. No se promete extraer todas las webs.

### F9. HU-09 Adjuntos documentales e imágenes

| Aspecto | Diseño y aceptación propuestos |
|---|---|
| Propósito | Incorporar PDF, DOCX, JPG y PNG conservando archivo y texto utilizable cuando exista |
| Previos / dependencias | HU-02/03/07/08 según secuencia, límite de tamaño acordado, muestras, gateway Storage; Azure para cierre CA02 |
| Frontend | Archivo/imagen, tipo/tamaño, progreso real, confirmación o rechazo, estado sin texto |
| Backend | POST/GET /contents/{id}/attachment o multipart elegido; gateway Blob y extractores; autorización de descarga |
| Entidades | contents con storage_uri/metadatos/estado y análisis relacionado; sin binario PostgreSQL |
| Validaciones / permisos | Solo cuatro formatos, límite configurado, firma/MIME, tamaño real, permisos por caso y límites de extracción |
| Tecnologías | SDK Blob/Azurite, pypdf/python-docx/Pillow propuestos, OCR opcional explícito, tests |
| Dificultad / esfuerzo | Alta, 8 SP |
| Riesgos | Cloud sin acceso, malware/ZIP bomb, sin OCR, metadatos huérfanos, blob público, compensación fallida |
| Viabilidad actual | Desarrollo local posible; cierre real CA02 bloqueado mientras no exista cuenta Blob. Foundry no es requisito para almacenar |

Pruebas: CA01 aceptar los cuatro tipos bajo límite; CA02 upload real a Blob y metadatos/referencia PostgreSQL consultables; CA03 PDF textual/DOCX extraen o preparan texto comprobable; CA04 escaneado/imagen sin OCR/texto o fallo expresa limitación sin inventar; CA05 tipo ajeno y tamaño límite+1 rechazados claramente. E1 documento permitido, E2 imagen permitida con estado de texto, E3 incompatible y E4 sin texto legible. Probar además firma falsa, PDF corrupto/cifrado, Storage caído, rollback y descarga ajena.

Demostración: subir documento e imagen, mostrar blob privado y metadato, recuperar con permiso, rechazar archivo grande/no admitido y mostrar sin texto. Evidencia: identificador de objeto real, respuesta/BD y tests de límites. DONE: cinco CA/cuatro E incluyendo Azure real. Azurite produce implementación local contra emulación, etiquetada parcial para CA02; carpeta de archivos local no demuestra Blob. No exigir OCR perfecto: el CA permite informar que no se obtuvo texto.

### F10. HU-10 Registro de contexto del contenido

| Aspecto | Diseño y aceptación propuestos |
|---|---|
| Propósito | Conservar origen, autor, canal y motivo para revisión profesional |
| Previos / dependencias | HU-07–09 según secuencia; detalle consultable. Se puede preparar con texto sin cloud, pero aceptación consecutiva depende de 09 |
| Frontend | Cuatro campos identificados en Nuevo análisis; bloque de contexto en detalle |
| Backend | POST /contents con contexto; GET /contents/{id} o /analyses/{id} lo recupera; no necesita endpoint adicional separado |
| Entidades | contents con campos nullable de contexto y relación analyses.content_id |
| Validaciones / permisos | No inventar faltantes; longitud configurable/escape de texto; lectura autorizada; autor del contenido distinto de autor citado |
| Tecnologías | React/FastAPI/Pydantic/PostgreSQL y pruebas de formulario/persistencia |
| Dificultad / esfuerzo | Media, 3 SP |
| Riesgos | Guardar cuatro significados en una cadena mezclada, exigir datos opcionales, no consultarlos después |
| Viabilidad actual | Técnicamente tras registro; formalmente condicionada a HU-09 real y HU-06 |

Pruebas: CA01 cuatro campos visibles; CA02 completo/parcial/faltante no rellena valores supuestos; CA03 contexto unido al mismo contenido/análisis; CA04 detalle tras recarga conserva valores. E1 completo, E2 solo origen/motivo, E3 consulta posterior. Probar caracteres españoles y denegación de lectura ajena.

Demostración: crear caso completo, otro con origen/motivo, abrir ambos tras recarga y comparar campos vacíos. Evidencia: payload, BD y detalle del mismo ID. DONE: cuatro CA/tres E; no basta guardar contexto en estado React. Primer objetivo de recepción completo si 01–09 están aceptadas.

### F11. HU-11 Identificación única de análisis

| Aspecto | Diseño y aceptación propuestos |
|---|---|
| Propósito | Código y fecha/hora automáticos, identidad estable incluso al reintentar |
| Previos / dependencias | HU-02/07/10; identidad técnica ya preparada en 07; listado/detalle y reintento mínimo de futuras 18/19/25 |
| Frontend | Código/fecha en detalle y consulta desde bandeja o historial mínimo |
| Backend | ID/código/created_at backend en creación; GET /analyses y /analyses/{id}; retry del mismo recurso con control concurrente |
| Entidades | analyses.id/code/created_at e idempotency_key; audit_logs para intento |
| Validaciones / permisos | Unicidad BD, fecha de servidor UTC, no aceptar código cliente; acceso por caso; ID inmutable |
| Tecnologías | UUID/código legible elegido, PostgreSQL UNIQUE, FastAPI/React/tests |
| Dificultad / esfuerzo | Media por dependencias, 3 SP |
| Riesgos | Código repetido por contador frontend, fechas locales ambiguas, crear análisis nuevo en reintento |
| Viabilidad actual | Identificación local viable; cierre completo requiere reintento observable. Sin ejecución real no afirmar recuperación PLN |

Pruebas: CA01 generación backend/unicidad incluso creaciones concurrentes; CA02 fecha/hora automáticas; CA03 mismos datos en detalle y acceso desde bandeja o historial; CA04 reintento permitido mantiene ID/código. E1 crear caso, E2 dos análisis distintos, E3 reintento conserva código. No exigir simultáneamente bandeja e historial completos porque el CA dice bandeja o historial.

Demostración: dos casos con códigos distintos y fechas; abrir desde listado; reintentar un caso fallido permitido y comparar identidad antes/después. Con proveedor simulado, declarar el escenario de identidad como prueba controlada y recuperación real de HU-18 pendiente. Evidencia: claves/fechas en BD y respuestas de retry del mismo caso. DONE: cuatro CA/tres E reales para la funcionalidad de identificación y reintento que se afirma; un botón sin ejecución no cumple CA04. No aceptar por ello toda HU-18.

### F12. HU-12 Integración de PLN mediante backend

| Aspecto | Diseño y aceptación propuestos |
|---|---|
| Propósito | Obtener respuesta real Foundry/Phi mediante adaptador sin exponer credenciales |
| Previos / dependencias | HU-07/10/11, texto procesable, contrato, endpoint exacto, suscripción/permisos/cuota; preparar estados/errores de 17/18 |
| Frontend | Procesamiento y consulta de estado/resultado disponible; llamadas solo API propia |
| Backend | POST /analyses/{id}/process; adaptador Foundry independiente, timeout y errores tipados |
| Entidades | analyses con modelo/prompt/estado/tiempos; auditoría segura de fallo/correlación |
| Validaciones / permisos | Caso autorizado, texto no vacío y limitado, claves backend; sin resultado exitoso si falla proveedor |
| Tecnologías | FastAPI, cliente/API o SDK compatible con oferta real, Foundry/Phi, settings y pruebas con doble y servicio real |
| Dificultad / esfuerzo | Alta, 8 SP |
| Riesgos | Falta de suscripción/cuota, incompatibilidad API, salida variable, latencia/costo, retiro 17/01/2027 |
| Viabilidad actual | Especificación/adapter y pruebas locales preparables; integración real bloqueada por falta de acceso confirmada por equipo |

Pruebas: CA01 módulo separado invoca Foundry real; CA02 request usa texto del análisis y contrato definido; CA03 inspección de build/red/respuestas/logs sin claves privadas; CA04 respuesta registra modelo y prompt usados; CA05 distingue éxito, credencial inválida, red/timeout, 429 y fallas de proveedor. E1 servicio real disponible y respuesta asociada, E2 inspección navegador y E3 caída externa conserva caso.

Demostración: caso de muestra persistido, ejecución desde backend local a endpoint real, respuesta correlacionada y metadatos; luego provocar falla controlada de configuración/red y comprobar que no se pierde el caso. Mostrar red del navegador sin claves. Evidencia: request ID/correlación sanitizada, deployment/modelo/prompt, tiempos y estado antes/después. DONE: cinco CA/tres E con servicio real; fake o reproducción de respuesta grabada no cierra HU-12.

### F13. HU-13 Normalización de respuesta del PLN

| Aspecto | Diseño y aceptación propuestos |
|---|---|
| Propósito | Admitir solo respuesta completa/coherente antes de presentarla como validada |
| Previos / dependencias | HU-12, contrato de Memoria y estructura de indicadores; preparar error recuperable |
| Frontend | Procesamiento/error, sin prioridad/score definitivos ante salida inválida |
| Backend | Validador/adaptador reutilizado por process; no necesita endpoint de normalización público |
| Entidades | analyses/risk_indicators en transacción; estado/error y auditoría, metadatos modelo/prompt |
| Validaciones / permisos | Enum exacto LOW/MEDIUM/HIGH, entero estricto 0–100, campos requeridos; traducción Alta/Media/Baja para UI; permisos del caso |
| Tecnologías | Pydantic estricto, FastAPI, PostgreSQL, pytest y fixtures contractuales |
| Dificultad / esfuerzo | Media, 5 SP |
| Riesgos | Coerción a entero, default cero/Baja, aceptar JSON incompleto, inferir modelo/prompt de texto LLM |
| Viabilidad actual | Validadores muy viables localmente; cadena real y aceptación consecutiva dependen de 12 |

Pruebas: CA01 tres niveles válidos y rechazo de desconocido; CA02 límites 0/100 aceptados, -1/101/75.5/boolean/string/null rechazados como score final; CA03 conserva indicadores/evidencia/explicación/modelo/prompt del contrato, lista vacía válida; CA04 omitir cada campo obligatorio y probar tipo inválido no guarda resultado validado; CA05 error de validación persiste como recuperable y no pierde caso. E1 válida, E2 fuera de rango, E3 nivel desconocido.

Demostración: respuestas controladas claramente rotuladas para errores/límites, más respuesta real de HU-12; consultar BD y comprobar que inválidas no tienen salida validada. Evidencia: matriz del contrato y filas/estados, fuente de cada prueba real/simulada. DONE: cinco CA/tres E y persistencia consistente; pruebas con fixture no se presentan como integración real completada. No inventar umbrales score-prioridad.

### F14. HU-14 Presentación de prioridad del caso

| Aspecto | Diseño y aceptación propuestos |
|---|---|
| Propósito | Recomendar Alta/Media/Baja como prioridad editorial de revisión |
| Previos / dependencias | HU-12/13; listado mínimo preparatorio de HU-19, detalle y permisos |
| Frontend | Badge/texto en Resultado y misma prioridad en Bandeja; pendiente/error sin nivel definitivo |
| Backend | GET /analyses/{id} y GET /analyses entregan misma fuente validada, sin recalcular |
| Entidades | analyses.priority_level y estado/resultado; no tabla nueva |
| Validaciones / permisos | Un nivel válido por resultado; sin salida válida no priorizar; permisos de consulta filtrados por backend |
| Tecnologías | React, API tipada, PostgreSQL, tests UI/API/E2E |
| Dificultad / esfuerzo | Media, 3 SP |
| Riesgos | Bandeja y detalle divergen; mapear error a Baja; interpretar color como veredicto; números mock |
| Viabilidad actual | UI/contrato preparables con fixtures; recorrido real depende de 12/13 y no está disponible hoy |

Pruebas: CA01 cada nivel validado se muestra exactamente como Alta/Media/Baja; CA02 detalle y bandeja coinciden con BD del mismo caso; CA03 etiqueta prioridad de revisión, no veredicto; CA04 estados sin resultado/error no muestran nivel definitivo. E1 HIGH→Alta, E2 coherencia entre vistas, E3 caso fallido sin prioridad válida. No se requiere construir contadores/filtros de HU-19/20 para satisfacer CA02, sí filas reales consultables.

Demostración: abrir caso real desde bandeja, comparar detalle/BD; usar casos sintéticos separados para cubrir tres niveles y fallos sin esperar que LLM produzca niveles deseados. Evidencia: vínculo por ID, payload/registro y ambas vistas. DONE: cuatro CA/tres E y origen real verificable para cadena IA; fixtures se identifican y no demuestran invocación Foundry.

### F15. HU-15 Visualización de score de priorización

| Aspecto | Diseño y aceptación propuestos |
|---|---|
| Propósito | Mostrar score 0–100 para ordenar atención sin confundirlo con probabilidad factual |
| Previos / dependencias | HU-12/13/14; vistas que presenten score y resultado persistido válido |
| Frontend | Resultado con número/100 y aclaración explícita; misma cifra en cualquier otra vista que la use |
| Backend | Mismos GET detalle/lista; score de BD sin cálculo alterno ni default final |
| Entidades | analyses.priority_score, estado y referencia al resultado validado |
| Validaciones / permisos | Solo entero 0–100 validado, no placeholder numérico definitivo en pendiente/error; acceso al caso |
| Tecnologías | React/API tipada/PostgreSQL y pruebas UI/API/E2E |
| Dificultad / esfuerzo | Baja, 3 SP |
| Riesgos | Símbolo % o semáforo presentado como certeza; cero por falta de datos; score distinto entre vistas |
| Viabilidad actual | UI/test local preparable; cierre de cadena real condicionado a 12–14 |

Pruebas: CA01 límites y 75 muestran número en rango; CA02 coincide exactamente con entero normalizado guardado; CA03 texto indica priorización, no porcentaje de falsedad/certeza factual; CA04 pendiente/fallo/sin resultado muestran ausencia de score final, no 0. E1 score 75 con explicación, E2 pendiente sin final, E3 coherencia de dos vistas. Usar fixtures identificadas para valores exactos, más ejecución real para recorrido integrado.

Demostración: abrir resultado real y comparar API/BD/UI; mostrar caso sintético 75 identificado para reproducir E1; revisar otro pendiente sin número final y comprobar segunda vista cuando presente score. Evidencia: captura con aclaración, registro de mismo ID y origen de prueba. DONE: cuatro CA/tres E sin afirmar que fixture valida Foundry. El usuario debe comprender qué prioriza el valor; no se añade una fórmula de falsedad.

## G. Hoja de ruta secuencial y verificable

### G1. Preparación sin aceptar historias posteriores

Antes de código, revisar este informe y acordar las decisiones de J. Preparar un acta breve de alcance de la demostración, sin editar los originales. Abrir gestión de acceso Azure/Blob/Foundry en cuanto el equipo decida contratar/activar recursos; este análisis no los creó. Resolver el antecedente de Feria con evidencia del equipo, sin inferirlo del acta OE2.

Las tareas preparatorias de HU futuras están permitidas por la solicitud, pero la aceptación permanece HU-01→02→…→15. Ejemplos necesarios: ID técnico/fecha/idempotencia desde HU-07; detalle desde HU-10; listado mínimo para HU-11/14; reintento mínimo para HU-11; estados/errores para HU-12/13; auditoría de cambios de rol desde HU-04. No declarar HU-17/18/19/25/28 completas por incorporar una parte.

HU-06 es una dependencia de aceptación transversal. Opción fiel al texto actual: preparar las ocho vistas y las acciones esenciales reales necesarias para sus escenarios, sin aceptar fuera de orden las HU posteriores; el esfuerzo anticipado debe presupuestarse y no cabe en un simple layout. Si no se alcanza, HU-06 queda parcial y no se acepta formalmente HU-07. Una precisión del profesor que acote qué acciones debe demostrar HU-06 puede registrarse como decisión de aceptación, pero no se presume aprobada ni permite sustituir acciones por pantallas simuladas. Cambiar CA requeriría cambio explícito de backlog, separado de este análisis.

### G2. Secuencia exacta y puntos de control

El esfuerzo SP es original. La columna de complejidad/riesgo es estimación del análisis y no conversión de SP a horas. Condición común para avanzar en aceptación: todos los CA/E de la ficha pasan, evidencia adjunta y ningún bloqueo de la HU previo abierto.

| Orden | Entregable demostrable | Prueba mínima y condición para avanzar | Riesgo/dependencia | SP |
|---|---|---|---|---|
| 01 | React y FastAPI arrancan según README | Instalación limpia, health y configuración faltante sin secretos | Toolchain entre PCs | 3 |
| 02 | Esquema completo PostgreSQL reproducible | Cadena válida, FK inválida rechazada y referencia de objeto | Modelo/restricciones | 8 |
| 03 | Login real con tres roles | Credenciales válidas/incorrectas, cuenta inactiva, acceso directo protegido | Semilla segura y sesión | 5 |
| 04 | Cambio persistido de rol solo admin | Rol inválido/no admin rechazados, auditoría y permisos vigentes | Claims obsoletos/jerarquía | 5 |
| 05 | Asignar/cambiar supervisor | Rol incompatible rechazado y casos anteriores intactos | Política de cambio de rol | 5 |
| 06 | Ocho vistas adaptables y acciones esenciales usables | Matriz desktop/móvil, acciones y tabla extensa; si faltan, detener aceptación | Funciones futuras/Figma real | 5 |
| 07 | Texto persistido con autor y caso | Vacío/espacios/doble clic, recarga y continuidad al procesamiento disponible | Idempotencia y HU-06 | 3 |
| 08 | URL con texto recuperable o fallback | Disponible/malformada/inaccesible y SSRF controlado | Internet/web externa | 3 |
| 09 | Cuatro formatos y referencia Blob real | Documento/imagen, tipo/tamaño/sin texto y prueba cloud | Cuenta Blob, parsers, posible OCR | 8 |
| 10 | Contexto completo o parcial consultable | Cuatro campos, no inventar faltantes y recuperar después | Cierre previo 09 y detalle | 3 |
| 11 | Código/fecha estables y recuperables | Dos análisis distintos y reintento mismo código | Listado/reintento preparatorios | 3 |
| 12 | Invocación real Foundry/Phi | Éxito correlacionado, fallo seguro, modelo/prompt y navegador sin claves | Suscripción/cuota/endpoint/retiro | 8 |
| 13 | Contrato validado atómicamente | Válido, fuera de rango, nivel/campo/tipo inválido; error recuperable | Variabilidad del proveedor | 5 |
| 14 | Prioridad real coherente detalle/bandeja | Tres niveles y fallo sin prioridad | Listado mínimo y salida validada | 3 |
| 15 | Score consistente y explicado | 75, límites, pendiente sin número y coherencia entre vistas | Resultado real de 12/13 | 3 |

Puntos de control recomendados: P1 tras HU-02, instalación y datos; P2 tras HU-05, cuentas/seguridad; P3 cierre integral de HU-06; P4 HU-07, primer registro funcional; P5 HU-10, recepción con contexto y adjuntos reales; P6 HU-11, identidad/recuperación; P7 HU-13, proveedor y contrato; P8 HU-15, prioridad/score. En cada punto conservar versión demostrable; no construir nuevos módulos encima de datos o permisos defectuosos.

### G3. Plan para el sábado 7 de noviembre

Quedan miércoles, jueves y viernes completos antes de la revisión; el martes puede servir para preparación según hora disponible. Dedicación intensiva no elimina aprendizaje, descansos, revisión cruzada o espera de acceso cloud. No hay velocidad histórica para prometer todos los SP.

| Día | Trabajo propuesto entre dos integrantes | Punto de decisión |
|---|---|---|
| Martes 3 | Revisar informe, decidir contratos/roles, verificar herramientas y cerrar alcance de revisión | No iniciar código hasta aprobación solicitada por el equipo |
| Miércoles 4 | HU-01 y esquema HU-02; revisión cruzada y migración desde limpio | Si HU-02 no pasa, no abrir tres frentes de funciones |
| Jueves 5 | HU-03 y luego HU-04; frontend/API pueden trabajarse simultáneamente con contrato común | Permisos negativos y cambio real de rol antes de seguir |
| Viernes 6 | HU-05, regresión 01–05 y guion; preparar análisis del alcance HU-06 | Congelar versión estable; no declarar HU-06 completa sin sus ocho vistas/acciones |
| Sábado 7 | Arranque de copia limpia, demostración y evidencia por HU aceptada | Mostrar claramente alcance entregado y dependencias abiertas |

Meta razonable para esa revisión: HU-01 a HU-05 como objetivo máximo inicial de aceptación, sujeto a que sus pruebas pasen. Si el ritmo real no permite cinco, cerrar hasta HU-03 de forma sólida y reportar lo restante pendiente. Si hay capacidad adicional, preparar layout/diseño de HU-06; no prometer HU-10 o HU-15 por disponibilidad horaria. El primer incremento de negocio sigue siendo HU-07, posterior al cierre de HU-06; no se disfraza HU-05 como producto completo de triaje.

El mejor corte funcional a mediano plazo es HU-10 una vez obtenida evidencia Blob real. El mejor corte de menor esfuerzo que ya recibe datos es HU-07. Si se bloquea Azure en HU-09, mantener HU-08 como último prefijo funcional aceptado, suponiendo 06 resuelta. Podrá prepararse contexto después en una rama o trabajo técnico, pero HU-10 no se acepta saltando HU-09. Sin cierre de 06, el último prefijo sigue siendo 05. Si se llega a HU-11 pero falta Foundry, detener aceptación allí y presentar validadores/UI posteriores como preparación, no integración.

## H. Estado y viabilidad

### H1. Estado real a la fecha

| Grupo | Estado en aplicación | Qué permite avanzar |
|---|---|---|
| HU-01 | Pendiente, iniciable tras aprobación | Herramientas y guía de arranque |
| HU-02–05 | Pendientes, requieren anteriores | PostgreSQL/esquema, cuentas seguras y permisos reales |
| HU-06 | Pendiente; diseño preparable, aceptación transversal sin resolver | Ocho vistas reales/adaptables, acciones esenciales y evidencia Figma; no basta el plugin |
| HU-07–08 | Pendientes, técnicamente locales | Persistencia/autorización y HU-06 para aceptación consecutiva |
| HU-09 | Pendiente; cierre cloud bloqueado externamente | El equipo confirmó ausencia de suscripción; Azurite permite desarrollo, Blob real cierra CA02 |
| HU-10–11 | Pendientes con dependencias | 09 para secuencia; detalle/listado/contexto y reintento mínimo |
| HU-12 | Integración real bloqueada externamente | Suscripción, acceso exacto, cuota/despliegue, credenciales y presupuesto |
| HU-13–15 | Pendientes; contrato/UI preparables con datos explícitos | Pruebas locales y cadena real 12; no validar integración con timeout Figma |
| HU-16–30 | Pendientes y fuera de incremento inicial | Matriz E y dependencias; solo preparación justificada |

No se ha intentado login a Azure, probado credenciales, llamado Foundry, migrado BD o ejecutado pruebas funcionales. Los bloqueos se basan en recursos faltantes confirmados y en documentos, no en un error observado en una integración existente.

### H2. Información que todavía falta

1. Archivo/exportación o acceso a diseños Figma reales, en especial ocho vistas móviles y sus acciones. El código del plugin no los contiene.
2. Alcance de acciones esenciales para aceptar HU-06 en el orden exigido. No se presume aceptación parcial como DONE.
3. Cuenta Azure/Blob/Foundry, región/modalidad, cuota, costo y plazo de activación. No compartir claves en chat o frontend.
4. Límite de archivo, límites de texto/tiempo, cardinalidad de adjuntos y decisión OCR. No hay valores numéricos aprobados en HU-09.
5. Contrato de tipos/severidades, campos obligatorios y eventuales reglas score-prioridad; no hay umbrales aprobados.
6. Política exacta de lectura después de reasignar caso/cambiar supervisor y si habrá una o varias organizaciones en el mismo despliegue.
7. Evidencia de cierre de Feria en acta 4 y decisiones del docente sobre demostración de esta semana.
8. Duración disponible diaria concreta y experiencia del equipo con stack/toolchain para afinar estimación después del primer día.

Estas incertidumbres no impiden aprobar arquitectura y empezar HU-01; sí afectan las HU específicas señaladas. No se exige contratar toda Azure para comenzar.

## I. Cinco riesgos técnicos principales

| Riesgo | Impacto y señal observable | Mitigación proporcional | Cuándo comprobar |
|---|---|---|---|
| 1. Foundry inaccesible, cuota/costo o retiro del modelo | HU-12–15 no pueden demostrar recorrido real; acceso inexistente hoy y retiro publicado 17/01/2027 | Adapter desacoplado, prueba real pequeña tras obtener acceso, registrar oferta/versiones y presupuesto; decisión explícita antes de cualquier sustitución | Gestión de acceso en preparación, prueba antes de comprometer HU-12 |
| 2. Salida generativa inválida o presentada como certeza | Score/tipo fuera de contrato o explicación no factual se muestra como resultado | Pydantic estricto, prompt versionado, validación transaccional, sin default Baja/0, etiquetas de priorización y separación de juicio humano | HU-12/13 y vistas 14/15, con fixture adversarial y servicio real |
| 3. Permisos insuficientes o secretos expuestos | Usuario lee caso ajeno, cambia rol o accede a archivo privado | Hash seguro/JWT, rol vigente de BD, permiso por recurso/equipo, Storage privado, secretos backend y logs sanitizados | HU-03–05; repetir al agregar consulta/archivo, no solo al final |
| 4. URL/archivos no confiables y extracción | SSRF, expansión ZIP, contenido enorme/corrupto, texto inventado | Revalidar destinos/redirects, acotar red/bytes/CPU, firmas/MIME y límites, parsers mantenidos, estados sin texto y entrada manual | Antes de aceptar HU-08/09 |
| 5. Duplicados, pérdida o sobrescritura de trazabilidad | Doble clic/reintento duplica caso, fallo deja objeto huérfano, revisión cambia salida original | Idempotencia por operación + UNIQUE, commit previo a red, transición atómica, compensación Blob/BD, historia separada y resultados inmutables | HU-02/07/09/11–13 y después revisión humana |

Riesgo de planificación adicional: 70 SP más dependencias transversales en pocos días y simulación confundida con avance. Mitigación: corte diario, revisión cruzada, evidencias CA/E y prefijo aceptado sin saltos. No se resuelve aumentando infraestructura.

## J. Recomendación final y decisiones para comenzar

Para este sábado recomiendo apuntar inicialmente hasta HU-05 verificadas, con corte menor HU-03 si el ritmo no alcanza. Después, resolver aceptación integral de HU-06 y completar HU-07 como primer incremento de negocio real. Meta funcional siguiente HU-10 con Blob real; HU-15 es un incremento posterior condicionado a Foundry. Esta recomendación mantiene las treinta historias originales y no declara completa ninguna función por tener pantalla.

Antes de programar: aprobar este análisis, confirmar expectativas de HU-06 y del profesor para sábado, fijar toolchain y contratos mínimos, cerrar reglas de cuentas/rol/supervisión, preparar PostgreSQL y muestras, decidir límites de extracción. Tramitar Azure sin convertir el despliegue completo en prerrequisito de HU-01. Verificar continuidad de Phi en el horizonte académico antes de gastar en integración.

Distribución propuesta, no atribución de experiencia previa: Harold coordina backend/modelo/migraciones/autorización y luego gateway/adaptador; Victor coordina frontend/rutas/formularios/responsive y guion de demostración. Ambos acuerdan contrato API y datos antes de trabajar en paralelo dentro de la misma HU. El otro integrante revisa permisos, persistencia y pruebas de la parte entregada; intercambiar responsabilidades en un recorrido completo para que ambos puedan demostrar cualquier HU seleccionada. Cambiar esta distribución según experiencia real, sin separar permanentemente conocimiento de BD y UI.

Cada historia se desarrolla como un incremento vertical: contrato → persistencia/regla → endpoint → UI → prueba negativa/positiva → evidencia → revisión. Paralelizar frontend y backend bajo contrato no permite aceptar HU posteriores fuera de orden. Reservar capacidad diaria para integración y regresión; no dejar la unión de capas para el viernes.

Decisiones que deben cerrarse primero: sesión/JWT y propagación de cambio de rol; esquema/PK/FK y datos iniciales; alcance verificable de HU-06; API de creación/idempotencia; límites/contexto/archivo; política de acceso al caso tras cambios de equipo. Antes de HU-12: modalidad/endpoint exacto y continuidad Phi, contrato de salida, prompts y estado/error/reintento. Las decisiones posteriores de supervisión/revisión se preparan en el modelo sin implementar sus pantallas por anticipado sin justificación.

Para evitar retrabajo: mantener PostgreSQL desde local, migraciones versionadas, frontend sin secretos, gateways configurables para Blob/Foundry, IDs estables, timestamps UTC, datos originales separados de resultados/revisiones, build estático, API REST y errores tipados. Probar una integración pequeña real con Blob y Foundry antes de montar toda Azure. Luego el despliegue será trabajo de configuración, identidad, red, pruebas y operación; no una reescritura del dominio.

### J1. Recomendaciones separadas de requisitos originales

Vite/TypeScript/SQLAlchemy/Alembic/pytest/Playwright, campos físicos extra de metadatos, nombres de endpoints, JWT en memoria, tamaños de viewport, revisión cruzada y distribución de integrantes son recomendaciones de este informe. No cambian requisitos de negocio. OCR avanzado, multitenancy, múltiples adjuntos por caso, reglas matemáticas de score, creación de usuarios desde UI, recuperación de contraseña y worker durable no se consideran funciones aprobadas por inferencia. Se incorporan solo si una necesidad real y una decisión explícita lo justifican.

Cualquier flexibilización de Azure real en HU-09, modificación de los CA de HU-06 o sustitución del modelo se documentará como propuesta de cambio y requerirá decisión del equipo/profesor según corresponda. Este informe no realiza esos cambios. Tampoco resuelve como aprobado el antecedente administrativo de Feria.

### J2. Validación de este informe

Se verificó inventario, lectura de fuentes, conteo de HU/CA/escenarios/SP, títulos exactos, inclusión de A–J, cobertura de fichas 01–15 y preservación de hashes originales. La comprobación de hashes se reporta al cierre del anexo 2. No son pruebas del producto. No se crearon frontend, backend, tablas o endpoints, ni se modificaron Contexto o el plugin Figma.

## Anexo 1. Backlog original completo

Transcripción del documento aportado por el equipo, obtenida de sus treinta tablas. Se conserva redacción, IDs, descripciones, metadatos, criterios y todos los escenarios, reorganizados para lectura Markdown. No representa ejecución de pruebas. En caso de discrepancia de formato, prevalece el DOCX original. Identificadores de prueba propuestos: T-HUxx-CAxx y T-HUxx-Exx; estado de ejecución de todos ellos: pendiente.

### Original HU-01 Estructura inicial del proyecto

Sprint 1   |   Prioridad: Alta   |   3 SP   |   Vista / artefacto: Transversal

Como integrante del equipo de desarrollo, quiero disponer de un repositorio organizado para frontend, backend y documentación, para iniciar el desarrollo de forma mantenible.

| Referencia | Criterio de aceptación original |
|---|---|
| HU-01/CA01 | El repositorio separa el código de React, FastAPI y la documentación técnica en directorios identificables. |
| HU-01/CA02 | Existe una guía de instalación local con las dependencias y los comandos de inicio de ambos componentes. |
| HU-01/CA03 | El frontend y el backend pueden iniciarse localmente sin errores de configuración pendientes. |
| HU-01/CA04 | Las variables sensibles se configuran fuera del código fuente y se entrega solo un archivo de ejemplo sin credenciales reales. |

| Escenario original | DADO | CUANDO | ENTONCES |
|---|---|---|---|
| 1. Inicio de la base técnica | dispongo del repositorio y de las dependencias indicadas | ejecuto los comandos de inicio documentados | el frontend y el backend se inician y muestran una respuesta de funcionamiento |
| 2. Configuración incompleta | falta una variable de entorno obligatoria | intento iniciar el componente que la necesita | el sistema informa el problema de configuración sin mostrar secretos |
| 3. Consulta de estructura | abro el repositorio del proyecto | reviso las carpetas y la guía de instalación | identifico por separado frontend, backend y documentación |

### Original HU-02 Persistencia relacional del sistema

Sprint 1   |   Prioridad: Alta   |   8 SP   |   Vista / artefacto: Base de datos

Como integrante del equipo de desarrollo, quiero crear el esquema de datos relacional para usuarios, contenidos, análisis y su trazabilidad, para conservar información consistente durante el flujo de triaje.

| Referencia | Criterio de aceptación original |
|---|---|
| HU-02/CA01 | El esquema contempla usuarios, contenidos, análisis, indicadores, asignaciones, feedback y auditoría, con claves primarias y foráneas. |
| HU-02/CA02 | Las relaciones evitan guardar feedback o asignaciones asociados a análisis inexistentes. |
| HU-02/CA03 | Los datos de archivos guardan una referencia al almacenamiento de objetos, no el archivo binario en PostgreSQL. |
| HU-02/CA04 | El esquema puede crearse en un entorno de prueba mediante una migración o script reproducible. |

| Escenario original | DADO | CUANDO | ENTONCES |
|---|---|---|---|
| 1. Registro relacionado | existe un usuario y un contenido válidos | creo un análisis asociado y registro sus indicadores | la base de datos conserva los registros con relaciones válidas |
| 2. Referencia inexistente | intento almacenar un feedback para un análisis inexistente | ejecuto la operación de inserción | la base de datos rechaza la relación inválida |
| 3. Adjunto almacenado | un contenido tiene un archivo válido guardado en objetos | consulto su registro en PostgreSQL | encuentro la referencia o metadatos sin el binario completo |

### Original HU-03 Inicio de sesión por roles

Sprint 1   |   Prioridad: Alta   |   5 SP   |   Vista / artefacto: Inicio

Como usuario registrado del sistema, quiero iniciar sesión con mi correo y contraseña, para acceder únicamente a las funciones autorizadas para mi rol.

| Referencia | Criterio de aceptación original |
|---|---|
| HU-03/CA01 | El formulario de acceso solicita correo electrónico y contraseña y distingue los campos obligatorios. |
| HU-03/CA02 | El backend valida las credenciales y crea una sesión o token de acceso para un usuario autorizado. |
| HU-03/CA03 | Se informa un error comprensible cuando las credenciales son incorrectas sin indicar qué dato falló. |
| HU-03/CA04 | Las pantallas y operaciones protegidas no son accesibles para quien no tenga una sesión válida. |
| HU-03/CA05 | El acceso exitoso dirige al usuario a una vista permitida para su rol. |

| Escenario original | DADO | CUANDO | ENTONCES |
|---|---|---|---|
| 1. Acceso correcto | tengo una cuenta registrada y activa | ingreso credenciales válidas y selecciono Ingresar | accedo a una pantalla autorizada para mi rol |
| 2. Credenciales incorrectas | estoy en la pantalla de inicio | ingreso una contraseña incorrecta | el sistema rechaza el acceso y muestra un mensaje genérico |
| 3. Acceso sin sesión | no he iniciado sesión | intento abrir directamente una pantalla protegida | el sistema impide el acceso y solicita autenticación |

### Original HU-04 Administración de usuarios y roles

Sprint 1   |   Prioridad: Alta   |   5 SP   |   Vista / artefacto: Administración

Como administrador, quiero consultar y modificar el rol de los usuarios registrados, para aplicar permisos diferenciados entre Verificador, Supervisor/Editor y Administrador.

| Referencia | Criterio de aceptación original |
|---|---|
| HU-04/CA01 | El módulo de administración presenta la lista de usuarios y su rol actual. |
| HU-04/CA02 | El administrador puede asignar uno de los tres roles definidos y guardar el cambio. |
| HU-04/CA03 | El backend comprueba el rol de quien solicita modificar permisos, no solo la interfaz. |
| HU-04/CA04 | Los cambios realizados quedan registrados para consulta de auditoría. |
| HU-04/CA05 | Los usuarios sin privilegios administrativos no pueden modificar roles. |

| Escenario original | DADO | CUANDO | ENTONCES |
|---|---|---|---|
| 1. Cambio de rol autorizado | he ingresado como administrador y existe un usuario registrado | selecciono un rol permitido y guardo | el usuario muestra su nuevo rol y se aplican sus permisos |
| 2. Intento sin permiso | he iniciado sesión como verificador | intento acceder a la operación de cambio de roles | la solicitud se rechaza por falta de autorización |
| 3. Rol no reconocido | he ingresado como administrador | envío un rol distinto de los tres permitidos | el backend rechaza el cambio sin alterar el rol existente |

### Original HU-05 Relación supervisor–verificador

Sprint 1   |   Prioridad: Alta   |   5 SP   |   Vista / artefacto: Administración

Como administrador, quiero asignar un supervisor a cada cuenta de verificador, para establecer una jerarquía de revisión y asignación de casos.

| Referencia | Criterio de aceptación original |
|---|---|
| HU-05/CA01 | La administración permite seleccionar un usuario de rol Supervisor/Editor para un verificador. |
| HU-05/CA02 | El sistema almacena la asociación y permite consultar al supervisor vigente del verificador. |
| HU-05/CA03 | No se permite asignar como supervisor a un usuario que no tenga ese rol. |
| HU-05/CA04 | Una reasignación de supervisor actualiza la relación sin eliminar análisis previos del verificador. |
| HU-05/CA05 | La modificación de la relación es exclusiva del administrador. |

| Escenario original | DADO | CUANDO | ENTONCES |
|---|---|---|---|
| 1. Asignación válida | existen un supervisor y un verificador registrados | selecciono al supervisor y guardo la relación | el verificador queda asociado al supervisor seleccionado |
| 2. Rol incompatible | el usuario seleccionado no tiene rol Supervisor/Editor | intento registrarlo como supervisor | el sistema no permite guardar esa asociación |
| 3. Cambio de supervisor | un verificador ya tiene supervisor | selecciono otro supervisor válido y guardo | se actualiza la relación y permanecen los análisis existentes |

### Original HU-06 Interfaz web adaptable

Sprint 1   |   Prioridad: Media   |   5 SP   |   Vista / artefacto: Todas

Como usuario del sistema, quiero utilizar las pantallas principales desde un equipo de escritorio o un dispositivo móvil, para realizar mis tareas sin perder acceso a controles importantes.

| Referencia | Criterio de aceptación original |
|---|---|
| HU-06/CA01 | Las vistas previstas —Inicio, Bandeja, Nuevo análisis, Procesamiento, Resultado, Historial, Supervisión y Administración— se adaptan al tamaño de pantalla. |
| HU-06/CA02 | Los formularios y acciones esenciales permanecen accesibles sin superposición de componentes. |
| HU-06/CA03 | Las tablas extensas disponen de una adaptación o desplazamiento que permite consultar sus datos. |
| HU-06/CA04 | La navegación mantiene una estructura coherente y legible entre escritorio y móvil. |

| Escenario original | DADO | CUANDO | ENTONCES |
|---|---|---|---|
| 1. Vista de escritorio | abro una pantalla del sistema en un navegador de escritorio | navego entre los módulos permitidos | los menús, formularios y acciones se muestran y funcionan |
| 2. Vista móvil | abro la misma pantalla en un navegador móvil | consulto el contenido y utilizo una acción principal | puedo completar la interacción sin que los controles queden ocultos |
| 3. Tabla con varias columnas | consulto una bandeja o historial desde una pantalla estrecha | reviso los registros y sus acciones | puedo acceder a todas las columnas o sus equivalentes adaptados |

### Original HU-07 Ingreso de contenido textual

Sprint 1   |   Prioridad: Alta   |   3 SP   |   Vista / artefacto: Nuevo análisis

Como verificador, quiero registrar un texto para solicitar su análisis, para crear un caso trazable de triaje.

| Referencia | Criterio de aceptación original |
|---|---|
| HU-07/CA01 | La vista Nuevo análisis contiene un campo para ingresar texto y una acción de registro o envío. |
| HU-07/CA02 | El sistema valida que el texto no esté vacío ni contenga solo espacios. |
| HU-07/CA03 | El contenido se guarda vinculado al usuario que lo registró. |
| HU-07/CA04 | El sistema confirma la creación del caso y permite continuar al procesamiento. |
| HU-07/CA05 | El botón de envío evita registros duplicados por clics repetidos mientras se procesa la solicitud. |

| Escenario original | DADO | CUANDO | ENTONCES |
|---|---|---|---|
| 1. Texto válido | he iniciado sesión como verificador | ingreso texto no vacío y confirmo el registro | el contenido queda guardado y se crea un caso asociado |
| 2. Texto vacío | estoy en Nuevo análisis | envío un campo de texto vacío o con espacios | se muestra un error y no se crea un caso vacío |
| 3. Envío repetido | estoy registrando un texto válido | presiono Enviar repetidas veces durante el procesamiento | no se generan casos duplicados por la misma acción |

### Original HU-08 Registro de enlaces como fuente

Sprint 1   |   Prioridad: Alta   |   3 SP   |   Vista / artefacto: Nuevo análisis

Como verificador, quiero registrar un enlace público como origen del contenido, para incorporar una fuente verificable al caso de análisis.

| Referencia | Criterio de aceptación original |
|---|---|
| HU-08/CA01 | El formulario acepta direcciones web con formato HTTP o HTTPS válido. |
| HU-08/CA02 | El enlace original queda asociado al contenido creado. |
| HU-08/CA03 | Cuando es posible obtener texto legible del enlace, se prepara para el flujo de análisis. |
| HU-08/CA04 | Si la extracción no está disponible o falla, se informa el problema y se permite ingresar texto manualmente. |
| HU-08/CA05 | Un enlace con formato inválido se rechaza antes de solicitar el procesamiento. |

| Escenario original | DADO | CUANDO | ENTONCES |
|---|---|---|---|
| 1. Enlace disponible | he iniciado sesión y dispongo de un enlace público válido | lo registro como fuente | el sistema conserva la URL y utiliza el texto recuperable si está disponible |
| 2. URL mal formada | estoy en Nuevo análisis | ingreso un enlace sin formato web válido | el sistema solicita corregirlo y no inicia el análisis |
| 3. Contenido inaccesible | ingreso una URL válida cuya página no puede extraerse | solicito analizar el contenido | el sistema informa la limitación y permite aportar el texto manualmente |

### Original HU-09 Adjuntos documentales e imágenes

Sprint 1   |   Prioridad: Alta   |   8 SP   |   Vista / artefacto: Nuevo análisis

Como verificador, quiero adjuntar archivos PDF, DOCX, JPG o PNG a un caso, para incorporar contenido recibido en distintos formatos sin perder su referencia.

| Referencia | Criterio de aceptación original |
|---|---|
| HU-09/CA01 | El formulario acepta únicamente PDF, DOCX, JPG y PNG, dentro del límite de tamaño configurado. |
| HU-09/CA02 | Los archivos admitidos se guardan en Azure Blob Storage y se registra su referencia y metadatos en PostgreSQL. |
| HU-09/CA03 | El sistema prepara o extrae texto cuando el formato y el contenido lo permiten. |
| HU-09/CA04 | Si un archivo no contiene texto utilizable o la extracción falla, se informa el estado sin inventar contenido. |
| HU-09/CA05 | Un archivo de tipo no admitido o demasiado grande se rechaza con un mensaje claro. |

| Escenario original | DADO | CUANDO | ENTONCES |
|---|---|---|---|
| 1. Documento admitido | selecciono un archivo PDF o DOCX válido | confirmo el adjunto | el archivo se almacena y el contenido conserva su referencia |
| 2. Imagen admitida | selecciono un archivo JPG o PNG válido | confirmo el adjunto | se guarda la referencia y se informa si existe texto utilizable para analizar |
| 3. Archivo incompatible | selecciono un archivo de un tipo no autorizado | intento adjuntarlo | el sistema rechaza el archivo e indica los tipos permitidos |
| 4. Archivo sin texto legible | adjunto un archivo permitido del que no se puede extraer texto | solicito continuar con el análisis | el sistema informa la limitación y no presenta una interpretación inventada |

### Original HU-10 Registro de contexto del contenido

Sprint 1   |   Prioridad: Media   |   3 SP   |   Vista / artefacto: Nuevo análisis

Como verificador, quiero añadir información de origen, autor, canal y motivo de revisión, para conservar contexto útil para la revisión periodística.

| Referencia | Criterio de aceptación original |
|---|---|
| HU-10/CA01 | La vista Nuevo análisis ofrece campos identificados para origen, autor, canal y motivo. |
| HU-10/CA02 | El verificador puede completar los campos disponibles sin que se inventen valores ausentes. |
| HU-10/CA03 | El contexto registrado se conserva relacionado con el contenido y el análisis. |
| HU-10/CA04 | La vista de detalle permite consultar la información contextual guardada. |

| Escenario original | DADO | CUANDO | ENTONCES |
|---|---|---|---|
| 1. Contexto completo | he ingresado un texto o fuente | completo los datos de contexto y guardo | el caso muestra los valores registrados |
| 2. Contexto parcial | solo conozco el origen y el motivo | guardo el contenido con esos campos | el sistema conserva lo ingresado y deja vacíos los demás |
| 3. Consulta posterior | existe un análisis con contexto registrado | abro el detalle del análisis | visualizo el contexto asociado al contenido |

### Original HU-11 Identificación única de análisis

Sprint 2   |   Prioridad: Alta   |   3 SP   |   Vista / artefacto: Bandeja / Resultado / Historial

Como integrante del equipo de desarrollo, quiero asignar a cada análisis un código único y fecha/hora de registro, para identificar y rastrear los casos sin ambigüedad.

| Referencia | Criterio de aceptación original |
|---|---|
| HU-11/CA01 | Cada análisis recibe un identificador único generado por el backend. |
| HU-11/CA02 | La fecha y hora de creación se registran de forma automática. |
| HU-11/CA03 | El identificador y la fecha se muestran en el detalle y pueden recuperarse desde la bandeja o historial. |
| HU-11/CA04 | Un reintento sobre un análisis existente mantiene su mismo identificador. |

| Escenario original | DADO | CUANDO | ENTONCES |
|---|---|---|---|
| 1. Creación de análisis | se ha registrado un contenido válido | creo una solicitud de análisis | el sistema asigna un código único y registra su fecha/hora |
| 2. Dos análisis distintos | existen dos contenidos registrados | genero un análisis para cada contenido | ambos análisis tienen códigos diferentes |
| 3. Reintento | un análisis existente requiere reintento | ejecuto el reintento permitido | el análisis conserva su código original |

### Original HU-12 Integración de PLN mediante backend

Sprint 2   |   Prioridad: Alta   |   8 SP   |   Vista / artefacto: Procesamiento

Como integrante del equipo de desarrollo, quiero conectar el servicio Microsoft Foundry con Phi-4-mini-instruct desde un adaptador de backend, para obtener análisis sin exponer la integración al navegador.

| Referencia | Criterio de aceptación original |
|---|---|
| HU-12/CA01 | El backend tiene un módulo de integración independiente que invoca Microsoft Foundry. |
| HU-12/CA02 | La petición utiliza contenido textual del análisis y un contrato de respuesta definido. |
| HU-12/CA03 | Las credenciales del servicio no se incluyen en el código del navegador ni en la respuesta al usuario. |
| HU-12/CA04 | El análisis conserva la identificación del modelo y la versión del prompt utilizado cuando se obtiene una respuesta. |
| HU-12/CA05 | La integración distingue respuestas exitosas de fallas de proveedor o red. |

| Escenario original | DADO | CUANDO | ENTONCES |
|---|---|---|---|
| 1. Solicitud válida | existe un análisis con texto procesable y el servicio externo está disponible | el backend invoca el adaptador | recibe una respuesta asociada al análisis y registra el modelo utilizado |
| 2. Credenciales protegidas | abro las herramientas del navegador de la aplicación | reviso las solicitudes realizadas desde el frontend | no encuentro claves o tokens privados del proveedor de PLN |
| 3. Falla externa | el proveedor no está disponible | solicito procesar un análisis | el backend registra la falla y mantiene el caso para recuperación |

### Original HU-13 Normalización de respuesta del PLN

Sprint 2   |   Prioridad: Alta   |   5 SP   |   Vista / artefacto: Procesamiento

Como integrante del equipo de desarrollo, quiero validar la estructura y los valores de la respuesta automática, para mostrar únicamente resultados completos y coherentes.

| Referencia | Criterio de aceptación original |
|---|---|
| HU-13/CA01 | El adaptador admite solo los niveles LOW, MEDIUM y HIGH y los normaliza para mostrarlos en español. |
| HU-13/CA02 | El score se valida como un número entero dentro del rango de 0 a 100. |
| HU-13/CA03 | La respuesta conserva indicadores, evidencia textual, explicación, modelo y versión del prompt según el contrato definido. |
| HU-13/CA04 | Si falta un campo obligatorio o contiene un valor inválido, el backend no guarda el resultado como validado. |
| HU-13/CA05 | Las fallas de validación se registran con un estado de error recuperable. |

| Escenario original | DADO | CUANDO | ENTONCES |
|---|---|---|---|
| 1. Respuesta válida | el proveedor devuelve campos y valores conformes al contrato | se ejecuta la validación del adaptador | la respuesta queda normalizada y lista para persistir |
| 2. Score fuera de rango | el proveedor devuelve un score mayor que 100 o menor que 0 | el backend valida el resultado | rechaza la respuesta y no la presenta como válida |
| 3. Nivel desconocido | el servicio devuelve una prioridad no contemplada | el adaptador procesa la respuesta | registra el error y conserva el análisis para recuperación |

### Original HU-14 Presentación de prioridad del caso

Sprint 2   |   Prioridad: Alta   |   3 SP   |   Vista / artefacto: Resultado / Bandeja

Como verificador, quiero visualizar una recomendación de prioridad Alta, Media o Baja, para identificar qué casos requieren una revisión preferente.

| Referencia | Criterio de aceptación original |
|---|---|
| HU-14/CA01 | El resultado muestra exactamente uno de los niveles Alta, Media o Baja cuando existe un análisis validado. |
| HU-14/CA02 | La bandeja muestra el mismo nivel de prioridad almacenado para cada análisis. |
| HU-14/CA03 | La interfaz identifica el valor como prioridad de revisión, no como veredicto verdadero/falso. |
| HU-14/CA04 | Un análisis sin respuesta válida no muestra una prioridad definitiva. |

| Escenario original | DADO | CUANDO | ENTONCES |
|---|---|---|---|
| 1. Prioridad disponible | existe un análisis validado con nivel HIGH | abro su detalle | visualizo la prioridad Alta como recomendación de revisión |
| 2. Coherencia entre vistas | un análisis validado aparece en la bandeja | abro su detalle desde la fila | la prioridad del detalle coincide con la de la bandeja |
| 3. Análisis fallido | el análisis tiene un estado de error | intento consultar el resultado | no se presenta una prioridad automática como si fuera válida |

### Original HU-15 Visualización de score de priorización

Sprint 2   |   Prioridad: Alta   |   3 SP   |   Vista / artefacto: Resultado / Bandeja

Como verificador, quiero consultar el score de priorización de un análisis, para ordenar mi atención sin confundir el valor con la probabilidad de falsedad.

| Referencia | Criterio de aceptación original |
|---|---|
| HU-15/CA01 | El resultado muestra el score como valor entre 0 y 100 cuando existe una respuesta válida. |
| HU-15/CA02 | El score visualizado coincide con el valor normalizado y almacenado por el backend. |
| HU-15/CA03 | La interfaz aclara que el score indica priorización y no porcentaje de falsedad ni certeza factual. |
| HU-15/CA04 | No se presenta un score numérico definitivo cuando falta un resultado validado. |

| Escenario original | DADO | CUANDO | ENTONCES |
|---|---|---|---|
| 1. Score válido | existe un análisis validado con score 75 | consulto su resultado | se muestra el valor 75 con una explicación de su significado de priorización |
| 2. Resultado pendiente | un análisis sigue en procesamiento | abro su vista de resultados | no se presenta un score final inexistente |
| 3. Consistencia del dato | un análisis validado aparece en dos vistas | consulto el score en ambas | el valor mostrado es coherente con el registro del análisis |

### Original HU-16 Indicadores y explicación del análisis

Sprint 2   |   Prioridad: Alta   |   5 SP   |   Vista / artefacto: Resultado

Como verificador, quiero consultar indicadores, evidencia textual y una explicación breve, para comprender por qué el caso recibió determinada prioridad.

| Referencia | Criterio de aceptación original |
|---|---|
| HU-16/CA01 | La pantalla Resultado presenta la explicación automática asociada al análisis. |
| HU-16/CA02 | Cada indicador recibido muestra, cuando corresponda, su tipo, severidad y evidencia textual. |
| HU-16/CA03 | La evidencia mostrada proviene de la respuesta del servicio y no es fabricada por la interfaz. |
| HU-16/CA04 | Si no se proporcionan indicadores, la pantalla indica esa ausencia sin inventarlos. |
| HU-16/CA05 | La interfaz aclara que la explicación es una ayuda para el triaje y requiere revisión humana. |

| Escenario original | DADO | CUANDO | ENTONCES |
|---|---|---|---|
| 1. Resultado con indicadores | un análisis validado tiene indicadores y explicación | abro su pantalla de resultado | visualizo la explicación y la evidencia textual correspondiente |
| 2. Sin indicadores | el resultado validado contiene una lista de indicadores vacía | consulto el detalle | el sistema indica que no se registraron indicadores en lugar de crearlos |
| 3. Resultado no disponible | el análisis aún no alcanza un estado validado | abro su detalle | el sistema informa el estado y no presenta una explicación inexistente |

### Original HU-17 Estados de procesamiento del análisis

Sprint 2   |   Prioridad: Alta   |   5 SP   |   Vista / artefacto: Procesamiento

Como integrante del equipo de desarrollo, quiero registrar el avance de las solicitudes de análisis por estados, para conocer en qué etapa se encuentra cada caso.

| Referencia | Criterio de aceptación original |
|---|---|
| HU-17/CA01 | El flujo registra los estados RECEIVED, NORMALIZING, REQUESTED, VALIDATED y PERSISTED según el progreso. |
| HU-17/CA02 | El estado vigente de cada análisis se conserva en la base de datos. |
| HU-17/CA03 | La interfaz de Procesamiento informa el estado actual de forma comprensible para el verificador. |
| HU-17/CA04 | Un procesamiento fallido puede terminar en PENDING o FAILED sin mostrarse como resultado persistido exitoso. |

| Escenario original | DADO | CUANDO | ENTONCES |
|---|---|---|---|
| 1. Flujo completo | existe contenido procesable y el proveedor responde correctamente | ejecuto un análisis | el sistema registra las transiciones previstas hasta PERSISTED |
| 2. Consulta durante ejecución | un análisis está siendo procesado | abro la vista de Procesamiento | se muestra un estado correspondiente a su avance real |
| 3. Interrupción de ejecución | el servicio externo falla antes de completar la validación | se actualiza el estado | el caso queda como pendiente o fallido y no como persistido |

### Original HU-18 Recuperación de errores y reintentos

Sprint 2   |   Prioridad: Alta   |   8 SP   |   Vista / artefacto: Procesamiento y errores

Como verificador, quiero recibir un aviso de fallo y reintentar un análisis no completado, para continuar el triaje sin perder contenido ni duplicar el caso.

| Referencia | Criterio de aceptación original |
|---|---|
| HU-18/CA01 | El sistema informa fallos de red o timeout con un mensaje comprensible y estado PENDING o FAILED. |
| HU-18/CA02 | El contenido original y su identificador permanecen almacenados después de la falla. |
| HU-18/CA03 | El usuario autorizado puede volver a ejecutar el análisis desde el mismo caso cuando sea recuperable. |
| HU-18/CA04 | Un reintento no crea otro análisis por la misma operación ni duplica resultados persistidos. |
| HU-18/CA05 | Los reintentos se controlan para evitar ejecuciones simultáneas del mismo caso. |

| Escenario original | DADO | CUANDO | ENTONCES |
|---|---|---|---|
| 1. Timeout | tengo un análisis cuyo proveedor no responde a tiempo | se cumple el tiempo de espera configurado | veo un estado recuperable y mi contenido sigue guardado |
| 2. Reintento exitoso | existe un caso pendiente por fallo temporal | selecciono Reintentar y el proveedor responde | se actualiza el mismo caso con el resultado válido |
| 3. Doble solicitud de reintento | un análisis está reintentándose | presiono Reintentar otra vez | el sistema evita ejecuciones duplicadas del mismo caso |

### Original HU-19 Bandeja priorizada con contadores

Sprint 2   |   Prioridad: Alta   |   5 SP   |   Vista / artefacto: Bandeja

Como verificador, quiero consultar una bandeja con recuentos de prioridad Alta, Media y Baja, para identificar rápidamente la distribución de casos por revisar.

| Referencia | Criterio de aceptación original |
|---|---|
| HU-19/CA01 | La bandeja muestra registros de análisis accesibles para el usuario autenticado. |
| HU-19/CA02 | Presenta contadores separados para Alta, Media y Baja sobre resultados con prioridad válida. |
| HU-19/CA03 | Los contadores coinciden con los registros que cumplen el mismo alcance de consulta. |
| HU-19/CA04 | Los análisis sin prioridad validada se distinguen y no se suman erróneamente a esos contadores. |
| HU-19/CA05 | Cada fila permite acceder al detalle de un análisis permitido. |

| Escenario original | DADO | CUANDO | ENTONCES |
|---|---|---|---|
| 1. Consulta de bandeja | existen análisis válidos con prioridades diferentes | abro la Bandeja | visualizo los registros y los tres contadores correspondientes |
| 2. Análisis pendiente | existen análisis en procesamiento sin prioridad definitiva | consulto los contadores | los casos sin prioridad válida no se contabilizan como Alta, Media o Baja |
| 3. Acceso al detalle | veo un análisis permitido en la lista | selecciono su registro | accedo al detalle de ese mismo análisis |

### Original HU-20 Búsqueda, filtros y orden de la bandeja

Sprint 2   |   Prioridad: Media   |   5 SP   |   Vista / artefacto: Bandeja

Como verificador, quiero buscar, filtrar y ordenar mis análisis registrados, para encontrar casos sin revisar manualmente toda la lista.

| Referencia | Criterio de aceptación original |
|---|---|
| HU-20/CA01 | La bandeja permite buscar por código o término disponible en el registro del análisis. |
| HU-20/CA02 | El usuario puede filtrar los resultados por prioridad y por estado cuando existen esos datos. |
| HU-20/CA03 | Las columnas relevantes admiten orden ascendente y descendente. |
| HU-20/CA04 | Cuando no existen coincidencias, se presenta un mensaje de lista vacía. |
| HU-20/CA05 | La búsqueda y el filtrado respetan los permisos de consulta del usuario. |

| Escenario original | DADO | CUANDO | ENTONCES |
|---|---|---|---|
| 1. Búsqueda de caso | existen varios análisis en mi bandeja | busco el código de uno de ellos | se muestran los registros coincidentes |
| 2. Filtro sin resultados | selecciono una prioridad que no tiene coincidencias | aplico el filtro | la bandeja indica que no hay resultados |
| 3. Orden inverso | tengo varios análisis con fechas diferentes | cambio el orden de la columna fecha | los registros se ordenan según la dirección seleccionada |
| 4. Intento de consultar otro equipo | inicio sesión sin permisos sobre análisis ajenos | utilizo la búsqueda | no aparecen registros a los que no tengo acceso |

### Original HU-21 Consulta del resultado automático original

Sprint 3   |   Prioridad: Alta   |   5 SP   |   Vista / artefacto: Resultado

Como verificador, quiero consultar el resultado inicial de la IA sin alteraciones, para compararlo con las revisiones humanas posteriores.

| Referencia | Criterio de aceptación original |
|---|---|
| HU-21/CA01 | El detalle presenta prioridad, score, indicadores y explicación originales cuando existen. |
| HU-21/CA02 | La salida automática validada se mantiene como registro no editable mediante las acciones de revisión. |
| HU-21/CA03 | Las observaciones humanas se guardan por separado y se distinguen visualmente del resultado automático. |
| HU-21/CA04 | El acceso al detalle respeta las autorizaciones del rol y la asignación del caso. |

| Escenario original | DADO | CUANDO | ENTONCES |
|---|---|---|---|
| 1. Detalle disponible | existe un resultado automático validado | abro el análisis | consulto la recomendación original y sus datos |
| 2. Revisión posterior | el análisis ya recibió una corrección humana | vuelvo a abrir su detalle | la salida original continúa visible sin sobrescritura |
| 3. Acceso ajeno | no estoy autorizado para el caso solicitado | intento abrir su URL de detalle | el backend impide consultar el contenido |

### Original HU-22 Decisión humana sobre la recomendación

Sprint 3   |   Prioridad: Alta   |   5 SP   |   Vista / artefacto: Resultado

Como verificador, quiero confirmar, ajustar o descartar la recomendación de prioridad, para registrar mi criterio profesional sin modificar la salida de la IA.

| Referencia | Criterio de aceptación original |
|---|---|
| HU-22/CA01 | El detalle ofrece tres acciones de revisión: Confirmar, Ajustar y Descartar. |
| HU-22/CA02 | La opción Ajustar permite registrar la prioridad corregida y una justificación. |
| HU-22/CA03 | La decisión humana se guarda con usuario y fecha/hora y queda ligada al análisis. |
| HU-22/CA04 | La salida automática original permanece sin cambios después de registrar la decisión. |
| HU-22/CA05 | No se guarda un ajuste si falta la prioridad corregida requerida. |

| Escenario original | DADO | CUANDO | ENTONCES |
|---|---|---|---|
| 1. Confirmación | existe un análisis válido pendiente de revisión humana | selecciono Confirmar y guardo | la decisión queda registrada con mi usuario y fecha/hora |
| 2. Ajuste fundamentado | considero incorrecta la prioridad sugerida | selecciono Ajustar, elijo otra prioridad y justifico | se registra la corrección sin alterar el resultado original |
| 3. Ajuste incompleto | selecciono Ajustar sin indicar prioridad corregida | intento guardar | el sistema informa el campo obligatorio y no registra el ajuste |
| 4. Descarte | el resultado no me resulta útil para el triaje | selecciono Descartar y registro una observación | se conserva el descarte como decisión humana diferenciada |

### Original HU-23 Corrección de la explicación automática

Sprint 3   |   Prioridad: Alta   |   5 SP   |   Vista / artefacto: Resultado

Como verificador, quiero registrar observaciones o correcciones sobre la explicación generada, para documentar errores de interpretación sin sobrescribir el texto original.

| Referencia | Criterio de aceptación original |
|---|---|
| HU-23/CA01 | El usuario puede registrar que la explicación automática es adecuada o requiere corrección. |
| HU-23/CA02 | Cuando se corrige, existe un campo para introducir la explicación u observación revisada. |
| HU-23/CA03 | La explicación automática original permanece visible e inalterada. |
| HU-23/CA04 | La observación se guarda con usuario y fecha/hora vinculados al análisis. |
| HU-23/CA05 | La corrección registrada puede consultarse posteriormente en el detalle o historial. |

| Escenario original | DADO | CUANDO | ENTONCES |
|---|---|---|---|
| 1. Explicación aceptada | consulto un análisis con explicación automática | la marco como adecuada | se registra mi evaluación sin modificar el original |
| 2. Corrección escrita | encuentro una explicación imprecisa | ingreso una corrección y guardo | el sistema conserva tanto la explicación original como la revisión |
| 3. Corrección vacía | selecciono corregir la explicación | intento guardar sin escribir la corrección | el sistema informa que debo completar el campo correspondiente |

### Original HU-24 Feedback sucesivo y respuestas del supervisor

Sprint 3   |   Prioridad: Alta   |   8 SP   |   Vista / artefacto: Resultado / Historial / Supervisión

Como verificador o supervisor/editor autorizado, quiero registrar varias observaciones y respuestas enlazadas a un análisis, para mantener una conversación de revisión trazable.

| Referencia | Criterio de aceptación original |
|---|---|
| HU-24/CA01 | Un análisis puede contener más de un registro de feedback, sin reemplazar los anteriores. |
| HU-24/CA02 | Cada feedback conserva autor, fecha/hora, contenido y referencia al análisis. |
| HU-24/CA03 | El Supervisor/Editor puede responder a un feedback permitido y su respuesta queda asociada al comentario de origen. |
| HU-24/CA04 | Los registros se presentan en una secuencia que permite identificar la relación entre comentario y respuesta. |
| HU-24/CA05 | El acceso a los comentarios y respuestas respeta los permisos de cada rol. |

| Escenario original | DADO | CUANDO | ENTONCES |
|---|---|---|---|
| 1. Nuevo feedback | existe un análisis al que tengo acceso | agrego una observación y la guardo | la observación aparece sin borrar comentarios anteriores |
| 2. Respuesta de supervisor | soy supervisor del caso y hay un feedback del verificador | respondo al comentario | la respuesta queda enlazada al feedback correspondiente |
| 3. Sin autorización | no pertenezco al equipo autorizado del análisis | intento comentar sobre él | el backend rechaza el registro del comentario |

### Original HU-25 Historial de revisiones y modificaciones

Sprint 3   |   Prioridad: Alta   |   8 SP   |   Vista / artefacto: Historial

Como verificador o supervisor/editor autorizado, quiero consultar las modificaciones y decisiones de un análisis, para reconstruir quién hizo cada cambio y cuándo.

| Referencia | Criterio de aceptación original |
|---|---|
| HU-25/CA01 | El historial identifica eventos de revisión, corrección, feedback y asignación asociados al análisis. |
| HU-25/CA02 | Cada evento registra al menos acción, responsable y fecha/hora. |
| HU-25/CA03 | Los eventos previos continúan disponibles después de una nueva modificación. |
| HU-25/CA04 | El historial distingue el resultado automático original de las actuaciones humanas. |
| HU-25/CA05 | Solo los usuarios autorizados pueden consultar el historial del caso. |

| Escenario original | DADO | CUANDO | ENTONCES |
|---|---|---|---|
| 1. Historia de cambios | el análisis tiene varias revisiones registradas | abro Historial | consulto los eventos con su responsable y fecha/hora |
| 2. Nueva modificación | ya existe un historial para un análisis | registro otra decisión permitida | el nuevo evento se agrega sin eliminar los anteriores |
| 3. Usuario no autorizado | no tengo permiso para un análisis ajeno | intento consultar su historial | se rechaza la operación |

### Original HU-26 Asignación y reasignación de análisis

Sprint 3   |   Prioridad: Alta   |   5 SP   |   Vista / artefacto: Supervisión

Como supervisor/editor, quiero asignar y reasignar casos a los verificadores bajo mi supervisión, para distribuir la carga de revisión de manera controlada.

| Referencia | Criterio de aceptación original |
|---|---|
| HU-26/CA01 | El supervisor ve los análisis que puede gestionar y la lista de verificadores de su equipo. |
| HU-26/CA02 | Puede asignar un análisis sin responsable a un verificador autorizado. |
| HU-26/CA03 | Puede reasignar un análisis existente a otro verificador de su equipo. |
| HU-26/CA04 | Cada cambio conserva el análisis original y registra responsable, destino y fecha/hora. |
| HU-26/CA05 | No puede asignar casos a verificadores fuera de su ámbito de autorización. |

| Escenario original | DADO | CUANDO | ENTONCES |
|---|---|---|---|
| 1. Primera asignación | tengo un análisis sin responsable y verificadores a cargo | selecciono un verificador y guardo | el caso queda asignado y el cambio es trazable |
| 2. Reasignación | un caso está asignado a un verificador de mi equipo | selecciono otro verificador permitido | se actualiza el responsable sin duplicar el análisis |
| 3. Destino no permitido | selecciono un verificador que no está bajo mi supervisión | intento asignar el caso | el sistema impide la asignación |

### Original HU-27 Panel operativo de supervisión

Sprint 3   |   Prioridad: Media   |   5 SP   |   Vista / artefacto: Supervisión

Como supervisor/editor, quiero consultar los casos sin asignar, en revisión y observados de mi equipo, para dar seguimiento al estado de la carga de trabajo.

| Referencia | Criterio de aceptación original |
|---|---|
| HU-27/CA01 | El panel distingue las categorías operativas Sin asignar, En revisión y Observados. |
| HU-27/CA02 | Los recuentos se calculan a partir de los casos que el supervisor está autorizado a gestionar. |
| HU-27/CA03 | El panel presenta una lista que permite identificar o abrir un caso de una categoría. |
| HU-27/CA04 | Los estados de gestión se distinguen de los estados técnicos de procesamiento de la IA. |
| HU-27/CA05 | Un usuario sin rol de Supervisor/Editor no puede abrir la supervisión de otros equipos. |

| Escenario original | DADO | CUANDO | ENTONCES |
|---|---|---|---|
| 1. Vista del equipo | he iniciado sesión como supervisor | abro el panel de Supervisión | veo los recuentos y casos de mi ámbito |
| 2. Caso observado | un verificador registra una observación que requiere atención | consulto el panel | el caso aparece en la categoría operativa correspondiente |
| 3. Acceso sin permisos | he iniciado sesión como verificador sin rol supervisor | intento abrir la supervisión de otro equipo | el sistema impide el acceso |

### Original HU-28 Registro de auditoría de acciones

Sprint 3   |   Prioridad: Alta   |   5 SP   |   Vista / artefacto: Transversal

Como administrador, quiero consultar eventos relevantes de autenticación, análisis, feedback y asignaciones, para revisar la trazabilidad de operaciones críticas.

| Referencia | Criterio de aceptación original |
|---|---|
| HU-28/CA01 | El backend registra eventos relevantes con fecha/hora, tipo de acción, usuario asociado cuando corresponda e identificador del recurso. |
| HU-28/CA02 | Las acciones de autenticación, decisiones humanas y cambios de asignación generan registros de auditoría. |
| HU-28/CA03 | El módulo administrativo permite consultar los eventos con un orden reconocible. |
| HU-28/CA04 | La auditoría evita incluir contraseñas, tokens o claves del proveedor. |
| HU-28/CA05 | El usuario sin privilegios no puede acceder al conjunto de eventos administrativos ni editar sus registros desde la interfaz. |

| Escenario original | DADO | CUANDO | ENTONCES |
|---|---|---|---|
| 1. Acción registrada | un usuario autorizado realiza una asignación | consulto los registros administrativos | encuentro el evento y su referencia sin datos secretos |
| 2. Inicio de sesión | un usuario realiza una autenticación | reviso los eventos de acceso | identifico el resultado de la operación y su fecha/hora |
| 3. Acceso prohibido | he iniciado sesión sin rol administrador | intento abrir el registro global de auditoría | la operación se rechaza |

### Original HU-29 Métricas operativas y estado de usuarios

Sprint 3   |   Prioridad: Media   |   5 SP   |   Vista / artefacto: Administración

Como administrador, quiero consultar métricas básicas del funcionamiento y el estado de las cuentas, para dar seguimiento al uso operativo del sistema.

| Referencia | Criterio de aceptación original |
|---|---|
| HU-29/CA01 | El panel muestra contadores basados en registros reales, como análisis registrados y estados de procesamiento. |
| HU-29/CA02 | El módulo de usuarios permite distinguir cuentas activas e inactivas si ese atributo está disponible en el esquema. |
| HU-29/CA03 | La información se obtiene del backend y no de valores fijos colocados en la interfaz. |
| HU-29/CA04 | Cuando no existen registros, los indicadores muestran cero o ausencia de datos sin inventar cifras. |
| HU-29/CA05 | Solo un administrador puede consultar las métricas y el estado global de usuarios. |

| Escenario original | DADO | CUANDO | ENTONCES |
|---|---|---|---|
| 1. Panel con actividad | existen análisis y usuarios registrados | abro Administración | visualizo métricas derivadas de los datos almacenados |
| 2. Sistema sin actividad | el entorno de prueba no tiene análisis | consulto las métricas | veo valores cero o indicación de falta de registros |
| 3. Usuario no autorizado | he iniciado sesión como verificador | intento acceder a las métricas globales | el backend deniega la consulta |

### Original HU-30 Validación del flujo con usuario final

Sprint 3   |   Prioridad: Alta   |   8 SP   |   Vista / artefacto: Validación OE4

Como integrante del equipo de investigación, quiero ejecutar un recorrido de tareas del producto con consentimiento informado y registrar los resultados, para comprobar la utilidad y funcionamiento de la aplicación con usuarios del segmento.

| Referencia | Criterio de aceptación original |
|---|---|
| HU-30/CA01 | Existe un protocolo de tareas que cubre acceso, registro, análisis, interpretación, revisión e historial, y las funciones de supervisión cuando aplica. |
| HU-30/CA02 | La participación exige contar con consentimiento informado documentado antes de la sesión. |
| HU-30/CA03 | Cada tarea ejecutada queda registrada como completada, no completada o con incidencia, acompañada de observaciones. |
| HU-30/CA04 | La sesión conserva evidencia verificable sin exponer contraseñas ni información personal innecesaria. |
| HU-30/CA05 | Los hallazgos se vinculan con las HU probadas y los criterios de calidad definidos para OE4. |

| Escenario original | DADO | CUANDO | ENTONCES |
|---|---|---|---|
| 1. Sesión consentida | un participante del perfil objetivo acepta el consentimiento informado | realiza las tareas previstas del protocolo | se documentan resultados y observaciones vinculados a las HU |
| 2. Falta de consentimiento | un posible participante no otorga su consentimiento | se propone iniciar la evaluación | no se ejecuta ni registra la sesión como evaluación autorizada |
| 3. Incidencia de tarea | un participante intenta una tarea y encuentra una dificultad | registro su resultado y observación | la incidencia queda identificada para corrección posterior |

## Anexo 2. Inventario y conservación de fuentes

| Archivo en Contexto | Bytes | SHA-256 original y confirmado al cierre |
|---|---|---|
| Acta Conformidad Objetivo 2 Meneses Elias.docx | 70585 | 66d5473694d2e7e20162f5b0a1fd7021235a2079dd634374276598178e5f8bb4 |
| Acta_reunion_1_asesor.pdf | 948584 | 9048e8dd88a2a5deb38473bff5d32dc7efe0e33a06009cf4732b4595a70ed828 |
| Acta_reunion_2_asesor.pdf | 945290 | 5bcf0907f829994a0359b3de85b88be2825965933caa6a96871a72ceee51900d |
| Acta_reunion_3_asesor.pdf | 683889 | 6645ed3374667a9dcbd1b31594fd2974924089f9d4e649821cccdbf5e4307ae3 |
| Acta_reunion_4_asesor.pdf | 681713 | d03051e567eab12ea4e58e8b03be520b457a3c145111402751bd8dbb65e2bba4 |
| Capstone_Meneses_Elias.docx | 4085581 | dc3e6bca986447f7401ca3aa1776fb136eaacf322bff6b278f904db63a465379 |
| conformidad-prueba.jpg | 130921 | 273d43d610eda80cc62e3d12c447a92d9ed12a59e2955e6c954160b1e54b0ca7 |
| HU_TP1_30_Historias_Usuario.docx | 77439 | bc2f21ecb40bf7b504951ea8dc317603f95ccce7b09345d11b96c342149067e7 |
| Memoria_Meneses_Elias.docx | 4687016 | 3af0911f559998cccecbe7030299c13fba4f0ca3afbd5d6d2424b9d49aabe325 |
| Project-Charter.docx | 881850 | 33694e75d0f8b1e27d73844ca97272d2543e1a600a0a13b549b88006947eb33e |
| images/01_c4_contexto.png | 482262 | 7cbe29969c992a6b00f4b734d4a25c74a82a68bd1774a8ddff17d2a88df704a9 |
| images/02_arquitectura_logica.png | 603468 | 35c52873798d6a8bbb75999adc9c8d1ee7b2be269d2b0f158b5321c479d6fd01 |
| images/03_arquitectura_fisica.png | 508985 | 38feeae2d387ddff80c1da19dbea6aa8370e6ea22a8b6faa392abdb1b0bbb5c0 |
| images/04_componentes.png | 755203 | 8b60edf8a484826fbf907b3184304c9b97cedbd7a6832c70abc96142a2407892 |
| images/05_modelo_logico_datos.png | 177156 | b852d88f8651ca9d302edf2a749e757325baf44529c6dea4f1ce1bc481a03fc9 |
| images/06_bpmn.png | 400958 | 6343231e6f1ac909786c550c5cdaa10e50e7fb3178426b9d79ae5ebf3e9d5aae |
| images/06_bpmn_final.png | 430957 | fca20a3138784673399f5f04321308994621a1f7f97ebca4ddc15a27a9e0a818 |
| images/07_casos_uso.png | 664938 | a94e6a10240fb0d8812d53fcba37f738578638d6f1d5499af4f9d978e92ec603 |

Fuentes complementarias del plugin, leídas sin ejecutar ni modificar:

| Archivo en TP1_UserFlow_Figma_Plugin_v3 | Bytes | SHA-256 al revisar |
|---|---|---|
| code.js | 10938 | a8b07d0f3002a6b266dfc34cb73666980d93e8c508506f33cf50cf723b34555b |
| manifest.json | 271 | 372d6d3da0834ac50d5695b99592e468ef56b065a51a47c5928b043eb6a3893a |
| README.md | 1107 | ba1e6be558bb7211d046a38a110b5cedfdd570a8d6d07b910727a9544642e2f5 |
| ui.html | 5556 | 14dfa3b84e13caa04f86a76fddb38e6f4d2bf8de9bd4b5db2b658c0faa0018ed |

Control final: 18/18 archivos originales de Contexto mantienen su hash de entrada. No se implementó código del producto. El único entregable creado dentro de TESIS APLICACION es este informe Markdown en docs; las extracciones y renders de análisis se mantuvieron fuera de esa carpeta.

## Anexo 3. Fuentes técnicas externas y límites de verificación

Consultadas el 3 de noviembre de 2026. Los enlaces de C/D respaldan disponibilidad pública, modalidades, emulación, herramientas y controles. No prueban elegibilidad, precios concretos ni despliegue en la cuenta del equipo. La disponibilidad por región y el calendario de retiro deben volver a comprobarse al activar recursos. No se autenticó ninguna cuenta ni se alteraron recursos cloud.

- Microsoft Learn: calendario de retiro, despliegue Foundry, modalidades, regiones, Azurite y calculadora de costos, enlazados junto a las afirmaciones de A/C.
- Microsoft: tarjeta Phi-4-mini-instruct en su repositorio oficial de Hugging Face, enlazada en C3.
- Documentación oficial de Vite, SQLAlchemy, Alembic, Pydantic y FastAPI, enlazada en C1.
- OWASP: guías de File Upload y SSRF, enlazadas en D6.

El informe distingue hechos observados, inferencias de dependencia y propuestas. Persisten dos límites de revisión: no se renderizaron páginas DOCX por falta del renderer LibreOffice y no se dispuso de los frames Figma reales. No corresponde afirmar que se verificó íntegramente el prototipo interactivo o que alguna HU funciona.
