"""Prepara solo el segundo supervisor demo; conserva intactas las tres cuentas previas."""

import hashlib
import json
import os
import secrets
import tempfile
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.admin.service import lock_user_roles
from app.auth.security import hash_password, verify_password
from app.core.config import PROJECT_ROOT, load_settings
from app.database import build_engine
from app.demo_accounts import DEMO_ACCOUNTS
from app.demo_credentials import FILENAME, read_private_accounts, secure_directory
from app.models import User

SECOND_EMAIL = "demo.editor2@tp1.invalid"


def original_signature(engine, accounts):
    with Session(engine) as session:
        result = {}
        for role, email in DEMO_ACCOUNTS.items():
            user = session.scalar(select(User).where(User.email == email))
            record = accounts.get(email, {})
            valid = bool(
                user
                and user.is_demo
                and user.is_active
                and user.role == role
                and verify_password(user.password_hash, record.get("contraseña", ""))
            )
            if not valid:
                raise ValueError(
                    "Cuenta demo original no verificada: no se modifica ni rota ninguna credencial"
                )
            result[email] = hashlib.sha256(
                (
                    str(user.id)
                    + user.role
                    + str(user.is_active)
                    + str(user.is_demo)
                    + user.password_hash
                    + record["contraseña"]
                ).encode()
            ).hexdigest()
        return result


def prepare_second_supervisor(engine, directory: Path | None = None):
    directory = directory or PROJECT_ROOT / "docs/local"
    secure_directory(directory)
    path = directory / FILENAME
    accounts = read_private_accounts(path)
    before = original_signature(engine, accounts)
    temporary = None
    try:
        with Session(engine) as session:
            lock_user_roles(session)
            existing = session.scalar(select(User).where(User.email == SECOND_EMAIL))
            if existing is not None and (
                not existing.is_demo or existing.role != "SUPERVISOR" or not existing.is_active
            ):
                raise ValueError("Conflicto de segunda cuenta: no se sobrescribió ningún usuario")
            record = accounts.get(SECOND_EMAIL, {})
            if existing is not None:
                if not verify_password(existing.password_hash, record.get("contraseña", "")):
                    raise ValueError(
                        "La segunda cuenta existe pero su clave privada no se puede verificar; no se rota"
                    )
                changed = False
            else:
                password = secrets.token_urlsafe(24)
                session.add(
                    User(
                        email=SECOND_EMAIL,
                        role="SUPERVISOR",
                        is_active=True,
                        is_demo=True,
                        password_hash=hash_password(password),
                    )
                )
                payload = json.loads(path.read_text(encoding="utf-8"))
                payload["cuentas"] = [
                    entry for entry in payload["cuentas"] if entry["correo"] != SECOND_EMAIL
                ]
                payload["cuentas"].append(
                    {
                        "rol": "Supervisor/Editor (segunda cuenta demo)",
                        "codigo_rol": "SUPERVISOR",
                        "correo": SECOND_EMAIL,
                        "contraseña": password,
                    }
                )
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
                changed = True
        secure_directory(directory)
        assert original_signature(engine, read_private_accounts(path)) == before
        return changed, before
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()  # Solo el temporal privado generado por esta llamada.


def main():
    settings = load_settings()
    if settings.environment != "development":
        raise SystemExit("Preparación permitida exclusivamente en desarrollo local")
    engine = build_engine(settings)
    try:
        changed, signature = prepare_second_supervisor(engine)
        baseline = PROJECT_ROOT / ".local/hu05-demo-baseline.json"
        baseline.parent.mkdir(exist_ok=True)
        if not baseline.exists():
            baseline.write_text(json.dumps(signature), encoding="utf-8")
        print(
            f"Segundo supervisor demo: {'creado' if changed else 'conservado'}. Las tres cuentas originales y sus credenciales permanecen intactas."
        )
    except (ValueError, OSError, RuntimeError):
        raise SystemExit(
            "Preparación detenida sin rotar credenciales existentes. Revisar conflicto o archivo privado."
        ) from None
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
