# Evidencia de Flujo End-to-End (OE3)

## Flujo real verificado
**Usuario → React (`frontend/src/`) → FastAPI (`backend/app/`) → PostgreSQL / Azurite → Microsoft Foundry (`Phi-4-mini-instruct`) → FastAPI (`normalization.py`) → PostgreSQL → React**

### 1. Entrada y Autenticación (HU-03)
- **Frontend**: `frontend/src/auth.tsx` envía `POST /api/v1/auth/login` con `Origin` válido.
- **Backend**: `backend/app/auth/router.py` valida contraseña con Argon2id (`security.py`) y emite cookie `HttpOnly` + `SameSite=strict`.

### 2. Registro de Contenido (HU-07, HU-08, HU-09, HU-10, HU-11)
- **Frontend**: `TextRegistration.tsx`, `UrlRegistration.tsx`, `FileRegistration.tsx`, `ContentContextFields.tsx`.
- **Backend**: `backend/app/contents/router.py`, `file_router.py`, `identity_router.py`. Genera UUID + código formal `AN-0000000000XX` y persiste en PostgreSQL (`contents`, `analyses`). Los binarios se guardan en Azurite/Blob (`storage.py`) y solo su referencia/hash en PostgreSQL.

### 3. Invocación a Microsoft Foundry (HU-12)
- **Backend**: `backend/app/inference/prompt.py` (`VERSION = "tp1-triage-v8"`) prepara el payload con `untrusted_content` y `unverified_context`.
- **Adaptador**: `backend/app/inference/provider.py` (`FoundryAdapter.infer`) invoca el endpoint HTTPS de Microsoft Foundry (`Phi-4-mini-instruct`) sin exponer credenciales al navegador.

### 4. Normalización Estricta y Persistencia (HU-13, HU-14, HU-15)
- **Normalizador**: `backend/app/inference/normalization.py` (`validate_output`, `VERSION = "tp1-triage-normalization-v4"`) valida JSON estricto:
  - `priority_level`: `LOW`, `MEDIUM`, `HIGH` (traducido a `Baja`, `Media`, `Alta`).
  - `priority_score`: entero `0..100`.
  - `indicators`: 0 a 3 objetos con `indicator_type`, `severity`, `evidence_text` (cita literal).
  - `explanation`: recomendación provisional terminada en `"Requiere revisión humana."`.

### 5. Verificación real ejecutada el 2026-11-26
Se ejecutaron **10 pruebas reales** contra `Phi-4-mini-instruct` + `validate_output`: **10/10 VALID** (ejemplos anonimizados en `EJEMPLOS_RESPUESTAS_FOUNDRY_ANONIMIZADAS.json`).
