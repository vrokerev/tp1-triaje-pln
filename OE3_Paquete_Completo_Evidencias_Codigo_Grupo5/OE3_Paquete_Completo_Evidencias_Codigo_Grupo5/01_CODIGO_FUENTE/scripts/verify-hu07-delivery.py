"""Evidencia reproducible HU-07; sin contenido privado, contraseñas ni tokens."""

import hashlib
import json
import subprocess
import sys
import xml.etree.ElementTree as ET
from datetime import UTC, datetime

from app.core.config import PROJECT_ROOT
from app.demo_credentials import FILENAME, read_private_accounts
from dotenv import dotenv_values

root = PROJECT_ROOT
accounts = read_private_accounts(root / "docs/local" / FILENAME)
assert len(accounts) == 4
secrets = [entry["contraseña"].encode() for entry in accounts.values()]
for key, value in dotenv_values(root / ".env").items():
    if (
        value
        and len(value) >= 12
        and any(
            marker in key
            for marker in ("PASSWORD", "KEY", "CONNECTION_STRING", "DATABASE_URL")
        )
    ):
        secrets.append(value.encode())
paths = set(
    subprocess.check_output(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
        cwd=root,
    )
    .decode()
    .split("\0")
) - {""}
assert "docs/local/ACCESOS_DEMO_LOCAL.txt" not in paths
for relative in paths:
    path = root / relative
    if path.is_file():
        content = path.read_bytes()
        assert not any(secret in content for secret in secrets), (
            f"Secreto detectado en {relative}"
        )
reports = {}
for name, expected in [
    ("backend-tests.xml", 105),
    ("frontend-tests.xml", 39),
    ("e2e-tests.xml", 2),
    ("hu03-e2e-tests.xml", 8),
    ("hu04-e2e-tests.xml", 6),
    ("hu05-e2e-tests.xml", 6),
    ("hu06-e2e-tests.xml", 24),
    ("hu07-e2e-tests.xml", 10),
]:
    cases = list(ET.parse(root / "docs/evidencias" / name).iter("testcase"))
    assert len(cases) == expected, f"Conteo inesperado en {name}"
    assert not any(
        case.find(kind) is not None
        for case in cases
        for kind in ("failure", "error", "skipped")
    ), f"Pruebas pendientes en {name}"
    reports[name] = {"passed": len(cases), "failed": 0, "skipped": 0}
    if name == "backend-tests.xml":
        selected = [
            case for case in cases if "test_text_content" in case.get("classname", "")
        ]
        assert len(selected) == 24
        extracted = ET.Element("testsuites", tests="24", failures="0", errors="0")
        suite = ET.SubElement(
            extracted,
            "testsuite",
            name="HU-07 extracted from complete backend run",
            tests="24",
            failures="0",
            errors="0",
            skipped="0",
        )
        suite.extend(selected)
        ET.ElementTree(extracted).write(
            root / "docs/evidencias/hu07-backend-tests.xml",
            encoding="utf-8",
            xml_declaration=True,
        )
preservation = subprocess.run(
    [sys.executable, str(root / "scripts/verify-hu07-preservation.py")],
    cwd=root,
    capture_output=True,
    check=False,
)
assert preservation.returncode == 0, (
    "No se pudo comprobar la conservación de datos previos"
)
demo = json.loads(
    (root / "docs/evidencias/hu05-demo-verification.json").read_text(encoding="utf-8")
)
assert demo["private_acl_verified"] and demo["private_file_ignored_and_untracked"]
assert len(demo["http_accounts"]) == len(demo["browser_accounts"]) == 4
(root / "docs/evidencias/hu07-demo-verification.json").write_text(
    json.dumps(
        {**demo, "hu07_preexisting_data_and_credentials_preserved": True},
        ensure_ascii=False,
        indent=2,
    )
    + "\n",
    encoding="utf-8",
)
services = json.loads(
    (root / "docs/evidencias/verificacion-servicios.json").read_text(encoding="utf-8")
)
assert services["contexto_unchanged"] and services["contexto_files_verified"] == 18
captures = []
for view in ("formulario", "confirmacion", "detalle", "pendiente"):
    for width in (390, 1280):
        path = root / f"docs/evidencias/hu07-{view}-{width}.png"
        assert path.exists()
        captures.append(
            {
                "path": path.relative_to(root).as_posix(),
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            }
        )
summary = {
    "verified_at": datetime.now(UTC).isoformat(),
    "hu07_status": "COMPLETE",
    "hu06_status": "PARTIAL",
    "tests": reports,
    "total_passed": sum(item["passed"] for item in reports.values()),
    "screenshots": captures,
    "postgresql_revision": services["postgresql"]["revision"],
    "new_migration_required": False,
    "existing_records_and_demo_credentials_preserved": True,
    "secrets_absent_from_git_files": True,
    "contexto_unchanged": True,
    "business_scope": "TEXT content + pending case, private retrieval, no PLN execution",
}
(root / "docs/evidencias/hu07-delivery-check.json").write_text(
    json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
)
print(
    "HU-07 completa: 200 pruebas aprobadas, persistencia real y datos/credenciales previos conservados. HU-06 sigue parcial."
)
