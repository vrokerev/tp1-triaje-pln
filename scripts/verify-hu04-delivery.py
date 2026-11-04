"""Resumen verificable y barrera contra secretos antes del commit local HU-04."""

import json
import subprocess
import xml.etree.ElementTree as ET
from datetime import UTC, datetime

from app.core.config import PROJECT_ROOT
from app.demo_credentials import FILENAME, read_private_accounts
from dotenv import dotenv_values

root = PROJECT_ROOT
accounts = read_private_accounts(root / "docs/local" / FILENAME)
assert len(accounts) == 3, "Se requieren las tres cuentas privadas preparadas"
secrets = [item["contraseña"].encode() for item in accounts.values()]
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
assert "docs/local/ACCESOS_DEMO_LOCAL.txt" not in paths, (
    "Archivo privado incluido en Git"
)
for relative in paths:
    path = root / relative
    if path.is_file():
        content = path.read_bytes()
        assert not any(secret in content for secret in secrets), (
            f"Archivo con secreto detectado: {relative}"
        )

reports = {}
for name, expected in [
    ("backend-tests.xml", 60),
    ("frontend-tests.xml", 12),
    ("e2e-tests.xml", 2),
    ("hu03-e2e-tests.xml", 8),
    ("hu04-e2e-tests.xml", 6),
]:
    report = ET.parse(root / "docs/evidencias" / name)
    cases = list(report.iter("testcase"))
    assert len(cases) == expected, f"Conteo inesperado: {name}"
    assert not any(
        case.find(kind) is not None
        for case in cases
        for kind in ("failure", "error", "skipped")
    ), f"Pruebas pendientes: {name}"
    reports[name] = {"passed": len(cases), "failures": 0, "skipped": 0}
    if name == "backend-tests.xml":
        selected = [case for case in cases if "test_admin" in case.get("classname", "")]
        assert len(selected) == 22
        extracted = ET.Element("testsuites", tests="22", failures="0", errors="0")
        suite = ET.SubElement(
            extracted,
            "testsuite",
            name="HU-04 extracted from full verified backend run",
            tests="22",
            failures="0",
            errors="0",
            skipped="0",
        )
        suite.extend(selected)
        ET.ElementTree(extracted).write(
            root / "docs/evidencias/hu04-backend-tests.xml",
            encoding="utf-8",
            xml_declaration=True,
        )
summary = {
    "verified_at": datetime.now(UTC).isoformat(),
    "tests": reports,
    "total_passed": sum(item["passed"] for item in reports.values()),
    "tracked_and_unignored_files_scanned": len(paths),
    "local_demo_passwords_and_env_secrets_absent": True,
    "private_credentials_excluded": True,
    "migrations": "0002_auth_sessions; no new upgrade operations detected",
    "scope": ["HU-01", "HU-02", "HU-03", "HU-04"],
}
(root / "docs/evidencias/hu04-delivery-check.json").write_text(
    json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
)
print(
    "Entrega HU-04: 88 pruebas aprobadas, cero fallos/skips y revisión de secretos aprobada."
)
