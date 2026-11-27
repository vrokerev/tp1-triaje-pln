# Modelo de Base de Datos (PostgreSQL + Alembic)

Migraciones verificadas en `backend/migrations/versions/`:
- `0001_initial_schema_initial_relational_schema_hu_02.py` hasta `0009_hu22_hu23_reviews.py`.

Tablas principales:
- `users`, `user_sessions`, `supervisor_assignments`
- `contents` (texto, URL, referencia a blob sin binario, contexto)
- `analyses` (UUID, código `AN-`, estado, modelo, versión de prompt)
- `normalized_results` (`priority_level`, `priority_score`, `explanation`)
- `analysis_indicators` (`indicator_type`, `severity`, `evidence_text`)
- `human_reviews`, `feedback_entries`, `audit_logs`
