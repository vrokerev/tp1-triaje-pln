# Arquitectura Real Implementada (OE3)

## Stack Tecnológico Verificado
- **Frontend**: React 19 + TypeScript + Vite (`frontend/package.json`).
- **Backend**: Python 3.12 + FastAPI + SQLAlchemy + Alembic + Pydantic v2 (`backend/pyproject.toml`).
- **Base de datos**: PostgreSQL (vía Docker Compose en puerto local `55432`).
- **Almacenamiento de objetos**: Azurite local (emulador de Azure Blob Storage en puerto `10000`). *Nota: Azure Blob Storage en la nube aún no ha sido verificado en vivo.*
- **Servicio PLN**: Microsoft Foundry (`Phi-4-mini-instruct`) vía API compatible OpenAI (`/openai/v1/`).

## Diagrama de Arquitectura Lógica (Mermaid)
```mermaid
flowchart LR
    U["Usuario (Verificador / Supervisor / Admin)"] --> R["Frontend React + Vite"]
    R -->|"HTTPS/JSON + Cookie HttpOnly"| F["Backend FastAPI (/api/v1)"]
    F -->|"SQLAlchemy / Alembic"| PG["PostgreSQL (Relacional)"]
    F -->|"Blob SDK"| AZ["Azurite / Azure Blob Storage"]
    F -->|"HTTPS API Key (solo backend)"| MF["Microsoft Foundry (Phi-4-mini-instruct)"]
```
