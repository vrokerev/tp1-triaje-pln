# Guion de Demostración ante el Profesor Diego Rojas (OE3)

1. **Preparación**: Abrir Docker Desktop -> `docker compose up -d --wait` -> iniciar backend (`uvicorn app.main:create_app --factory --app-dir backend --host 127.0.0.1 --port 18080`) y frontend (`npm run dev`).
2. **Health check**: Mostrar `http://127.0.0.1:18080/health/ready`.
3. **Login por roles (HU-03)**: Ingresar como Verificador (`demo.verificador@tp1.invalid`).
4. **Registro e Identidad (HU-07, HU-10, HU-11)**: Registrar un texto ficticio con contexto y mostrar el código `AN-`.
5. **Integración IA y Normalización (HU-12..HU-15)**: Ejecutar análisis, mostrar prioridad (`Alta`/`Media`/`Baja`), score (`N de 100`) y la aclaración de que **requiere revisión humana** (no es veredicto).
6. **Limitación a reconocer**: HU-09 usa Azurite local (pendiente Azure Blob cloud) y HU-16..HU-30 están en Product Backlog en Trello.
