# Componentes Implementados

| Componente | Responsabilidad | Tecnología | Ubicación | Estado |
|---|---|---|---|---|
| Auth | Login, sesiones HttpOnly, Argon2id, roles | FastAPI + Argon2 | `backend/app/auth/` | Implementado y verificado |
| Admin & Supervisión | Gestión de roles y jerarquía supervisor-verificador | FastAPI | `backend/app/admin/` | Implementado y verificado |
| Contents | Ingesta de texto, URL, archivos, OCR y contexto | FastAPI + Azurite | `backend/app/contents/` | Implementado (HU-09 parcial por Azure cloud) |
| Inference | Prompt v8, adaptador Foundry, normalización v4, score | FastAPI + httpx | `backend/app/inference/` | Implementado y verificado (10/10 real) |
| Review/Feedback/History | Decisiones humanas, feedback, historial y auditoría | FastAPI | `backend/app/*_router.py` | Implementado en backend/UI (en revisión) |
| Frontend SPA | 8 vistas adaptables (escritorio y móvil) | React + TS + Vite | `frontend/src/` | Implementado y verificado (177 tests) |
