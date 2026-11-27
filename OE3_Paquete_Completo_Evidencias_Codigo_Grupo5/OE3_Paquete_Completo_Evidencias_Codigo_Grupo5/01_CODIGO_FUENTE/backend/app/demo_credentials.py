"""Credenciales locales privadas autorizadas para las tres cuentas demo; nunca vía API."""

import argparse
import json
import os
import secrets
import shutil
import subprocess
import tempfile
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.admin.service import lock_user_roles
from app.auth.models import AuthSession
from app.auth.roles import ROLES
from app.auth.security import hash_password, verify_password
from app.core.config import PROJECT_ROOT, load_settings
from app.database import build_engine
from app.demo_accounts import DEMO_ACCOUNTS
from app.models import User

FILENAME = "ACCESOS_DEMO_LOCAL.txt"


def secure_directory(directory: Path):
    directory = directory.resolve()
    allowed = [(PROJECT_ROOT / "docs/local").resolve(), (PROJECT_ROOT / ".local").resolve()]
    if not any(directory == base or directory.is_relative_to(base) for base in allowed):
        raise ValueError("El archivo privado debe permanecer en el directorio local del proyecto")
    directory.mkdir(parents=True, exist_ok=True)
    if os.name == "nt":
        child_env = dict(os.environ)
        # PowerShell 7 puede heredar rutas de módulos incompatibles con Windows PowerShell.
        child_env.pop("PSModulePath", None)
        result = subprocess.run(
            [
                shutil.which("pwsh") or "powershell.exe",
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                str(PROJECT_ROOT / "scripts/protect-demo-directory.ps1"),
                "-Directory",
                str(directory),
            ],
            capture_output=True,
            check=False,
            env=child_env,
        )
        if result.returncode:
            raise RuntimeError(
                "No se pudo restringir el directorio de credenciales; no se escribieron claves"
            )
    else:
        directory.chmod(0o700)


def read_private_accounts(path: Path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return {entry["correo"]: entry for entry in data["cuentas"]}
    except (OSError, ValueError, KeyError, TypeError):
        return {}


def prepare_private_accounts(engine, directory: Path | None = None):
    directory = (directory or PROJECT_ROOT / "docs/local").resolve()
    secure_directory(directory)
    path = directory / FILENAME
    previous = read_private_accounts(path)
    temporary = None
    statuses, entries = [], []
    try:
        with Session(engine) as session:
            lock_user_roles(session)
            users = {
                u.email: u
                for u in session.scalars(select(User).where(User.email.in_(DEMO_ACCOUNTS.values())))
            }
            if any(not user.is_demo for user in users.values()):
                raise ValueError(
                    "Conflicto con una cuenta no-demo: no se sobrescribió ninguna cuenta"
                )
            for role, email in DEMO_ACCOUNTS.items():
                user = users.get(email)
                record = previous.get(email, {})
                password = record.get("contraseña", "")
                reusable = (
                    user is not None
                    and isinstance(password, str)
                    and len(password) >= 16
                    and record.get("codigo_rol") == role
                    and verify_password(user.password_hash, password)
                )
                if not reusable:
                    password = secrets.token_urlsafe(24)
                changed = user is None or not reusable or not user.is_active or user.role != role
                if user is None:
                    user = User(
                        email=email,
                        password_hash=hash_password(password),
                        role=role,
                        is_demo=True,
                        is_active=True,
                    )
                    session.add(user)
                else:
                    if not reusable:
                        user.password_hash = hash_password(password)
                    user.role = role
                    user.is_active = True
                    if changed:
                        session.execute(
                            update(AuthSession)
                            .where(AuthSession.user_id == user.id, AuthSession.revoked_at.is_(None))
                            .values(revoked_at=datetime.now(UTC))
                        )
                statuses.append({"role": role, "email": email, "changed": changed})
                entries.append(
                    {
                        "rol": ROLES[role],
                        "codigo_rol": role,
                        "correo": email,
                        "contraseña": password,
                    }
                )
            # HU-05 puede añadir un segundo supervisor; conservar su acceso privado.
            entries.extend(
                record for email, record in previous.items() if email not in DEMO_ACCOUNTS.values()
            )
            if any(item["changed"] for item in statuses) or not path.exists():
                payload = {
                    "uso": "Exclusivamente demostración local; no compartir ni subir a Git.",
                    "url_inicio": "http://127.0.0.1:5173/ingresar",
                    "cuentas": entries,
                    "instrucciones": "Abra la URL, copie correo y contraseña del rol elegido y pulse Ingresar. Cierre sesión para cambiar de cuenta.",
                }
                with tempfile.NamedTemporaryFile(
                    mode="w", encoding="utf-8", dir=directory, suffix=".tmp", delete=False
                ) as stream:
                    temporary = Path(stream.name)
                    json.dump(payload, stream, ensure_ascii=False, indent=2)
                    stream.write("\n")
                if os.name != "nt":
                    temporary.chmod(0o600)
                session.commit()
                os.replace(temporary, path)
                temporary = None
            else:
                session.commit()
        secure_directory(directory)
        return statuses, path
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()  # solo el archivo temporal creado por esta ejecución


def main():
    argparse.ArgumentParser(
        description="Preparación automática privada de cuentas demo HU-04"
    ).parse_args()
    settings = load_settings()
    if settings.environment != "development":
        raise SystemExit("La preparación privada se permite exclusivamente en desarrollo local")
    engine = build_engine(settings)
    try:
        statuses, path = prepare_private_accounts(engine)
        for item in statuses:
            print(f"{item['email']}: {'preparada' if item['changed'] else 'conservada'}")
        print(f"Credenciales disponibles solo en el archivo privado: {path}")
    except (ValueError, RuntimeError):
        raise SystemExit(
            "Preparación detenida: conflicto de cuenta o archivo privado no disponible. No se muestran credenciales."
        ) from None
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
