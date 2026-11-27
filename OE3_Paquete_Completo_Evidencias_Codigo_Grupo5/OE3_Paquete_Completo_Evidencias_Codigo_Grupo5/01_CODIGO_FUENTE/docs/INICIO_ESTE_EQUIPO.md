# Inicio local en este equipo

Preparado el 6 de noviembre de 2026. Docker Desktop ejecuta PostgreSQL y Azurite locales. El entorno `.venv-local` utiliza Python 3.13.0 instalado en este equipo y las dependencias de `backend/requirements.lock`. El `.venv` copiado se conserva, pero apunta a un Python 3.12 de otra computadora y no funciona aqui.

Para volver a iniciar, abra Docker Desktop y espere a que el motor este disponible. Desde la raiz del proyecto:

```powershell
docker compose up -d --wait
```

En una terminal:

```powershell
.\scripts\backend.ps1
```

En otra terminal:

```powershell
.\scripts\frontend.ps1 dev
```

No inicie duplicados si los puertos ya estan ocupados. Abra http://127.0.0.1:5173/ingresar. Las credenciales siguen en `docs/local/ACCESOS_DEMO_LOCAL.txt`, excluido de Git. El backend debe responder `ready` en http://127.0.0.1:18080/health/ready.

Esta instalacion creo volumenes nuevos porque no habia volumenes Docker de este proyecto. Se aplicaron las ocho migraciones y se crearon las cuatro cuentas demo reutilizando las contrasenas privadas existentes, sin modificar el archivo de accesos. Los casos y archivos historicos de la otra computadora no estan en estos volumenes; las evidencias copiadas no equivalen a una restauracion. Para recuperarlos hacen falta respaldos de PostgreSQL y del almacenamiento original.

Foundry conserva su configuracion privada y el presupuesto anterior. No se ejecutaron nuevas inferencias durante la preparacion. Posteriormente, con autorizacion del usuario, se ejecuto una unica prueba v2: HTTP 200, respuesta no JSON y normalizacion INVALID. El presupuesto adicional quedo agotado. Consulte `RESULTADO_FOUNDRY_V2_ESTE_EQUIPO.md`. Azurite es almacenamiento emulado local, no una cuenta Azure Storage.

Verificacion de preparacion: salud de PostgreSQL y esquema, HTTP 200 del frontend y 19 pruebas de prompt v2 y presupuesto. No equivale a ejecutar la bateria completa historica en Python 3.13.

Para detener los servicios de datos sin borrar volumenes:

```powershell
docker compose stop
```
