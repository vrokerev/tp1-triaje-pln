# Despliegue y Configuración

- **Desarrollo local**: `compose.yaml` levanta PostgreSQL (`127.0.0.1:55432`) y Azurite (`127.0.0.1:10000`).
- **Backend**: `uvicorn app.main:create_app --factory --app-dir backend --host 127.0.0.1 --port 18080`.
- **Frontend**: `npm run dev` en `frontend/` (`http://127.0.0.1:5173`).
- **Despliegue cloud**: Propuesto en Azure, aún no ejecutado en producción.
