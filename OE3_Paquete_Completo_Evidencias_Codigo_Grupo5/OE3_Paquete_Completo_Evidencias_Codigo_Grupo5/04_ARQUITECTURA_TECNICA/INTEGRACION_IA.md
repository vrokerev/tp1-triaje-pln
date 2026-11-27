# Integración con Microsoft Foundry (Phi-4-mini-instruct)

- **Adaptador**: `backend/app/inference/provider.py` (`FoundryAdapter`).
- **Prompt**: `backend/app/inference/prompt.py` (`VERSION = "tp1-triage-v8"`).
- **Normalización**: `backend/app/inference/normalization.py` (`VERSION = "tp1-triage-normalization-v4"`).
- **Control de presupuesto**: `backend/app/inference/real_budget.py` (evita consumo accidental).
- **Verificación real**: 10/10 llamadas reales exitosas el 2026-11-26.
