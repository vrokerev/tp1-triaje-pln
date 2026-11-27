# Matriz inicial HU-09

Fuente: HU-09 completa de `Contexto/HU_TP1_30_Historias_Usuario.docx`, «Adjuntos documentales e imágenes». Verificador: adjuntar PDF, DOCX, JPG o PNG a un caso conservando su referencia. Se revisaron Memoria, Capstone y modelo Content/Analysis/File Storage Gateway. No se modifican documentos Contexto.

| Criterio original | Implementación prevista | Prueba esperada |
|---|---|---|
| CA01 El formulario acepta únicamente PDF, DOCX, JPG y PNG, dentro del límite de tamaño configurado. | Extensión/firma/estructura/MIME, límite configurable 10 MiB, validación UI y API multipart | Cuatro formatos reales; vacío, extensión/MIME/firma, límites incluso sin Content-Length |
| CA02 Los archivos admitidos se guardan en Azure Blob Storage y se registra su referencia y metadatos en PostgreSQL. | SDK oficial con adaptador privado; Azurite local, referencia y metadatos en Content, caso PENDING transaccional | Binario real en Azurite, hash/propiedades/descarga idénticos, nuevas conexiones PostgreSQL; CA02 PARCIAL hasta prueba Azure cloud |
| CA03 El sistema prepara o extrae texto cuando el formato y el contenido lo permiten. | PDF con pypdf, DOCX ZIP/XML acotado y seguro; evaluar OCR local disponible para imágenes, sin servicios de pago | PDF seleccionable, párrafos/tablas DOCX, JPG/PNG con/sin texto; recursos acotados |
| CA04 Si un archivo no contiene texto utilizable o la extracción falla, se informa el estado sin inventar contenido. | READY/NO_TEXT/FAILED explícitos; caso sin texto conserva el archivo, no ejecuta PLN | PDF sin texto/escaneado/cifrado, imagen vacía, fallo/timeout de extractor |
| CA05 Un archivo de tipo no admitido o demasiado grande se rechaza con un mensaje claro. | Errores públicos seguros 413/415/422, sin rutas ni cuerpos privados | Rechazos desde UI/API antes de almacenar; nombres/path traversal, ZIP bomb y dimensiones |

E1 Documento admitido: PDF/DOCX → confirmar → objeto real/referencia. E2 Imagen admitida: JPG/PNG → confirmar → referencia y estado de texto real. E3 incompatible: tipo no autorizado → adjuntar → rechazo/tipos permitidos. E4 sin texto: permitido sin texto recuperable → continuar → limitación explícita sin interpretación inventada.

Consistencia prevista: serializar la misma clave idempotente mediante bloqueo transaccional PostgreSQL; objetos con UUID único, nunca nombre del usuario ni overwrite. Subir/verificar antes del commit, compensar solo el objeto propio si falla SQL. Para caídas abruptas, limpieza explícita de huérfanos con antigüedad de seguridad y comprobación de ausencia de referencia bajo bloqueo; nunca borrar objetos vigentes ni del entorno anterior. Descarga por endpoint autenticado, sin URL pública/SAS.

Procesamiento no confiable en proceso separado con límite de memoria y tiempo; ZIP expandido y píxeles acotados, sin ejecución de macros/JavaScript ni recursos externos. El antivirus no se afirma implementado. La extracción no es análisis de PLN. HU-06 permanece parcial y HU-10 no se implementa.
