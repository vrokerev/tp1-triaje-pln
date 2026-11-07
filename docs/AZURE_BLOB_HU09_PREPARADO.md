# HU-09 cloud: configuración preparada, pendiente de recurso autorizado

El 6 de noviembre de 2026 el usuario confirmó que todavía no existe Azure Storage. No hay Azure CLI ni credencial/sesión de suscripción disponible en este entorno. La clave de Foundry solo autentica ese recurso: no permite descubrir ni crear cuentas Storage. No se ha creado recurso, modificado permisos ni gastado en Blob cloud. HU-09 conserva estado PARCIAL, CA02 pendiente.

## Configuración concreta para revisar

La plantilla `docs/azure/hu09-storage-template.json` prepara una cuenta StorageV2 Standard_LRS, nivel Hot, TLS 1.2 mínimo y HTTPS obligatorio, acceso anónimo deshabilitado y contenedor privado `tp1-hu09-cloud`. No crea asignaciones RBAC ni expone claves en outputs. La red rechaza por defecto y permite únicamente la IPv4 pública que indique el titular; no se usa `0.0.0.0/0`. El uso de clave compartida queda habilitado para compatibilidad con el adaptador actual; la credencial se usa exclusivamente en un proceso de verificación aislado y nunca se publica. La plantilla está preparada y revisada como JSON, **no desplegada ni validada por ARM**.

Parámetros que debe decidir el titular: suscripción/grupo autorizado, nombre global único de cuenta, región permitida y dirección IPv4 pública de la máquina que realizará la prueba. No se inventan esos valores ni se cambia el recurso Foundry.

Costo potencial: capacidad almacenada, operaciones de escritura/lectura y tráfico de salida; depende de región, tarifas y acuerdo. La prueba propuesta sube únicamente dos archivos ficticios pequeños (PDF/PNG) y los conserva con su esquema aislado para evidencia. No se afirma costo cero ni una cifra contractual. Revisar la calculadora/tarifa de Azure y autorizar creación y prueba antes de desplegar. No hace falta instalar CLI en Windows: puede emplearse Portal > Implementar una plantilla personalizada > Crear una plantilla propia y seleccionar este JSON, o Cloud Shell autenticado.

## Prueba preparada

`scripts/verify-hu09-cloud.py` sin flags registra el bloqueo y no realiza operaciones cloud. Con `--execute-authorized-cloud` exige en el entorno privado del proceso:

- `HU09_CLOUD_CONNECTION_STRING`: credencial Storage privada, no la API key de Foundry.
- `HU09_CLOUD_ACCOUNT`: nombre de la cuenta autorizada.
- `HU09_CLOUD_CONTAINER`: contenedor existente y privado.

No imprimir ni pasar la conexión como argumento de línea de comandos. No escribirla en `.env` principal, que debe seguir apuntando a Azurite. El verificador comprueba primero endpoint HTTPS exacto y contenedor privado ya existente, crea un esquema PostgreSQL aislado persistente y dos usuarios temporales de prueba, reutiliza FastAPI/TestClient, validación/extracción de archivos y ObjectStore con el SDK oficial. Sube PDF/PNG, confirma metadatos/identidad con conexión nueva, recupera bytes por SDK y endpoint privado con SHA-256, vuelve a consultar y comprueba acceso anónimo, sin sesión y de otro Verificador. No invoca IA, no mueve los ocho objetos históricos ni elimina recursos.

Un manifiesto privado impide repetir automáticamente la prueba ante incertidumbre. El esquema y los dos objetos de prueba se conservan; su eventual eliminación exige una decisión posterior del titular. No se publican contraseñas, SAS, cookies ni cadenas de conexión en los reportes. Hasta ejecutar esta prueba contra Azure real no se declara cerrado CA02.

## Fuentes oficiales

- [Crear una cuenta y alternativas Portal/Cloud Shell](https://learn.microsoft.com/en-us/azure/storage/common/storage-account-create).
- [SDK oficial de Python](https://learn.microsoft.com/en-us/azure/storage/blobs/storage-quickstart-blobs-python).
- [Deshabilitar acceso anónimo](https://learn.microsoft.com/en-us/azure/storage/blobs/anonymous-read-access-configure).
- [Tarifas Blob](https://azure.microsoft.com/en-us/pricing/details/storage/blobs/).
