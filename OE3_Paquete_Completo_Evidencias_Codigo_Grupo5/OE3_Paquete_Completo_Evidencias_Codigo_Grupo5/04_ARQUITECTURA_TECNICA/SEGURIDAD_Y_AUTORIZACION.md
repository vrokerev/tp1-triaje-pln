# Seguridad y Autorización

- Contraseñas hasheadas con **Argon2id**.
- Sesiones en cookies `HttpOnly`, `SameSite=strict`.
- Validación de `Origin` contra `CORS_ORIGINS`.
- Roles: `VERIFIER`, `SUPERVISOR`, `ADMIN` verificados en backend.
- Secretos aislados en `.env` (nunca en `VITE_*` ni en Git).
