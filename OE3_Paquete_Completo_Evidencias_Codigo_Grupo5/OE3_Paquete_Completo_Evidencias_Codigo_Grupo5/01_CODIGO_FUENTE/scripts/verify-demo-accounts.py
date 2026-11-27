"""Comprueba cuentas locales con HTTP/navegador reales sin revelar secretos."""

import json
import os
import subprocess
from datetime import UTC, datetime

import httpx
from app.auth.router import COOKIE
from app.auth.security import verify_password
from app.core.config import PROJECT_ROOT, load_settings
from app.database import build_engine
from app.demo_accounts import DEMO_ACCOUNTS
from app.demo_credentials import FILENAME, read_private_accounts, secure_directory
from app.demo_supervisor import SECOND_EMAIL, original_signature
from app.models import User
from sqlalchemy import select
from sqlalchemy.orm import Session


def verify():
    root = PROJECT_ROOT
    settings = load_settings()
    if settings.environment != "development":
        raise RuntimeError("Esta verificación es exclusivamente local")
    directory = root / "docs/local"
    secure_directory(directory)
    private = directory / FILENAME
    accounts = read_private_accounts(private)
    expected = {email: role for role, email in DEMO_ACCOUNTS.items()}
    if SECOND_EMAIL in accounts:
        expected[SECOND_EMAIL] = "SUPERVISOR"
    assert set(accounts) == set(expected), "Falta el archivo privado completo"
    ignored = subprocess.run(
        ["git", "check-ignore", "--quiet", str(private)], cwd=root, check=False
    )
    assert ignored.returncode == 0, "El archivo debe estar excluido de Git"
    tracked = subprocess.check_output(["git", "ls-files", "--", str(private)], cwd=root)
    assert not tracked, "El archivo privado no puede estar en el índice"
    engine = build_engine(settings)
    results = []
    try:
        baseline = root / ".local/hu05-demo-baseline.json"
        if SECOND_EMAIL in accounts and baseline.exists():
            assert original_signature(engine, accounts) == json.loads(
                baseline.read_text(encoding="utf-8")
            ), "Las cuentas originales deben conservarse"
        for email, role in expected.items():
            record = accounts[email]
            with Session(engine) as session:
                user = session.scalar(select(User).where(User.email == email))
                valid = bool(
                    user
                    and user.is_active
                    and user.is_demo
                    and user.role == role
                    and user.password_hash.startswith("$argon2id$")
                    and verify_password(user.password_hash, record["contraseña"])
                )
                assert valid, "La cuenta demo no cumple su estado esperado"
            with httpx.Client(
                base_url="http://127.0.0.1:18080",
                headers={"Origin": "http://127.0.0.1:5173"},
                timeout=15,
            ) as client:
                response = client.post(
                    "/api/v1/auth/login",
                    json={"email": email, "password": record["contraseña"]},
                )
                assert (
                    response.status_code == 200 and response.json()["role"] == role
                ), "Inicio de sesión rechazado"
                cookie = client.cookies.get(COOKIE)
                assert client.get(f"/api/v1/access/{role}").status_code == 200
                for other in set(DEMO_ACCOUNTS) - {role}:
                    assert client.get(f"/api/v1/access/{other}").status_code == 403
                assert client.get("/api/v1/users").status_code == (
                    200 if role == "ADMIN" else 403
                )
                assert client.post("/api/v1/auth/logout").status_code == 204
                assert client.get("/api/v1/auth/me").status_code == 401
                client.cookies.set(COOKIE, cookie, path="/api/v1")
                assert client.get("/api/v1/auth/me").status_code == 401, (
                    "La sesión cerrada no debe ser reutilizable"
                )
            results.append(
                {
                    "role": role,
                    "email": email,
                    "postgresql_argon2id_active_demo": True,
                    "login": True,
                    "authorized_access": True,
                    "denied_other_roles": True,
                    "logout_revocation_replay": True,
                }
            )
    finally:
        engine.dispose()
    env = dict(
        os.environ,
        TP1_PRIVATE_DEMO_ACCOUNTS=json.dumps(list(accounts.values())),
        PLAYWRIGHT_BROWSERS_PATH=str(root / ".local/playwright"),
        TP1_DEMO_SCREENSHOT_PREFIX="hu05" if SECOND_EMAIL in accounts else "hu04",
    )
    browser = subprocess.run(
        [
            str(root / ".tools/node-v24.22.1-win-x64/node.exe"),
            str(root / "scripts/verify-demo-browser.mjs"),
        ],
        cwd=root,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert browser.returncode == 0, (
        "Falló la comprobación en navegador; no se imprimen parámetros privados"
    )
    evidence = {
        "verified_at": datetime.now(UTC).isoformat(),
        "scope": "Servicios de aplicación reales, sin cambios de roles",
        "http_accounts": results,
        "browser_accounts": json.loads(browser.stdout),
        "private_file_ignored_and_untracked": True,
        "private_acl_verified": True,
    }
    evidence["original_credentials_unchanged"] = bool(
        SECOND_EMAIL in accounts and baseline.exists()
    )
    report_name = (
        "hu05-demo-verification.json"
        if SECOND_EMAIL in accounts
        else "hu04-demo-verification.json"
    )
    (root / "docs/evidencias" / report_name).write_text(
        json.dumps(evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(
        f"{len(accounts)} cuentas demo verificadas: PostgreSQL, login HTTP/navegador, permisos y logout/revocación. Sin cambios de roles ni claves."
    )


if __name__ == "__main__":
    try:
        verify()
    except Exception:  # noqa: BLE001 -- Evitar parámetros privados en errores HTTP/Playwright.
        raise SystemExit(
            "Verificación demo incompleta. Revisar servicios y archivo privado; no se muestran credenciales."
        ) from None
