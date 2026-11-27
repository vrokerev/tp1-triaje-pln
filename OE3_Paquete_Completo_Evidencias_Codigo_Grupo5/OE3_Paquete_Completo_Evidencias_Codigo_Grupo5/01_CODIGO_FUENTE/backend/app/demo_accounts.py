"""CLI local HU-03. No es registro público ni administración general de usuarios."""

import argparse
import getpass
import secrets
import sys
from datetime import UTC, datetime

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.auth.models import AuthSession
from app.auth.security import hash_password
from app.core.config import load_settings
from app.database import build_engine
from app.models import User

DEMO_ACCOUNTS = {
    "VERIFIER": "demo.verificador@tp1.invalid",
    "SUPERVISOR": "demo.editor@tp1.invalid",
    "ADMIN": "demo.admin@tp1.invalid",
}


def prepare_accounts(engine, password_provider, reset=False):
    """No toca cuentas existentes salvo reset explícito de las tres marcas demo."""
    statuses = []
    with Session(engine) as session:
        rows = {
            row.email: row
            for row in session.scalars(select(User).where(User.email.in_(DEMO_ACCOUNTS.values())))
        }
        for role, email in DEMO_ACCOUNTS.items():
            row = rows.get(email)
            if row and (not row.is_demo or row.role != role):
                raise ValueError("Conflicto con una cuenta existente: no se realizó ningún cambio")
        for role, email in DEMO_ACCOUNTS.items():
            row = rows.get(email)
            if row is not None and not reset:
                statuses.append((email, "conservada"))
                continue
            password = password_provider(email)
            if not 12 <= len(password) <= 128:
                raise ValueError("La clave de demostración debe tener entre 12 y 128 caracteres")
            password_hash = hash_password(password)
            if row is None:
                row = User(
                    email=email,
                    role=role,
                    password_hash=password_hash,
                    is_active=True,
                    is_demo=True,
                )
                session.add(row)
                statuses.append((email, "creada"))
            else:
                row.password_hash = password_hash
                session.execute(
                    update(AuthSession)
                    .where(AuthSession.user_id == row.id, AuthSession.revoked_at.is_(None))
                    .values(revoked_at=datetime.now(UTC))
                )
                statuses.append((email, "contraseña restablecida; sesiones revocadas"))
        session.commit()
    return statuses


def main():
    parser = argparse.ArgumentParser(description="Cuentas locales de prueba HU-03")
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "--reset",
        action="store_true",
        help="Restablece SOLO contraseñas de cuentas demo, con entrada oculta",
    )
    group.add_argument(
        "--random",
        action="store_true",
        help="Crea con claves aleatorias no recuperables ni impresas; luego use --reset",
    )
    args = parser.parse_args()
    if not args.random and not sys.stdin.isatty():
        parser.error(
            "Use una terminal interactiva con entrada oculta; no envíe contraseñas por argumentos o tuberías"
        )
    config = load_settings()
    if config.environment != "development":
        parser.error("Este mecanismo se permite exclusivamente en desarrollo local")
    engine = build_engine(config)

    def ask(email):
        password = getpass.getpass(f"Contraseña local de prueba para {email} (mínimo 12): ")
        if password != getpass.getpass("Repita la contraseña: "):
            raise ValueError("Las contraseñas no coinciden")
        return password

    try:
        statuses = prepare_accounts(
            engine, (lambda _: secrets.token_urlsafe(24)) if args.random else ask, reset=args.reset
        )
        for email, status in statuses:
            print(f"{email}: {status}")
        if args.random:
            print(
                "Claves no guardadas ni mostradas. Para usar las cuentas, defina claves con --reset."
            )
    except ValueError as error:
        parser.exit(1, str(error) + "\n")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
