"""Consolida resultados reales HU-01..05 y verifica que Git no incluya secretos locales."""

import json
import subprocess
import xml.etree.ElementTree as ET
from datetime import UTC, datetime

from app.core.config import PROJECT_ROOT
from app.demo_credentials import FILENAME, read_private_accounts
from dotenv import dotenv_values

root = PROJECT_ROOT
accounts = read_private_accounts(root / "docs/local" / FILENAME)
assert len(accounts) == 4, "Se requieren las cuatro cuentas demo verificadas"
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
assert "docs/local/ACCESOS_DEMO_LOCAL.txt" not in paths
for relative in paths:
    path = root / relative
    if path.is_file():
        assert not any(secret in path.read_bytes() for secret in secrets), (
            f"Secreto detectado en {relative}"
        )
reports = {}
for name, expected in [
    ("backend-tests.xml", 81),
    ("frontend-tests.xml", 18),
    ("e2e-tests.xml", 2),
    ("hu03-e2e-tests.xml", 8),
    ("hu04-e2e-tests.xml", 6),
    ("hu05-e2e-tests.xml", 6),
]:
    cases = list(ET.parse(root / "docs/evidencias" / name).iter("testcase"))
    assert len(cases) == expected, f"Conteo inesperado en {name}"
    assert not any(
        case.find(kind) is not None
        for case in cases
        for kind in ("failure", "error", "skipped")
    ), f"Pruebas pendientes en {name}"
    reports[name] = {"passed": len(cases), "failures": 0, "skipped": 0}
    if name == "backend-tests.xml":
        selected = [
            case for case in cases if "test_supervision" in case.get("classname", "")
        ]
        assert len(selected) == 21
        extracted = ET.Element("testsuites", tests="21", failures="0", errors="0")
        suite = ET.SubElement(
            extracted,
            "testsuite",
            name="HU-05 extracted from complete backend run",
            tests="21",
            failures="0",
            errors="0",
            skipped="0",
        )
        suite.extend(selected)
        ET.ElementTree(extracted).write(
            root / "docs/evidencias/hu05-backend-tests.xml",
            encoding="utf-8",
            xml_declaration=True,
        )
demo = json.loads(
    (root / "docs/evidencias/hu05-demo-verification.json").read_text(encoding="utf-8")
)
assert demo["original_credentials_unchanged"] and demo["private_acl_verified"]
assert len(demo["http_accounts"]) == len(demo["browser_accounts"]) == 4
services = json.loads(
    (root / "docs/evidencias/verificacion-servicios.json").read_text(encoding="utf-8")
)
assert (
    services["contexto_unchanged"]
    and services["postgresql"]["revision"] == "0002_auth_sessions"
)
summary = {
    "verified_at": datetime.now(UTC).isoformat(),
    "tests": reports,
    "total_passed": sum(result["passed"] for result in reports.values()),
    "files_scanned": len(paths),
    "secrets_absent_from_tracked_and_unignored_files": True,
    "private_file_excluded": True,
    "original_demo_credentials_unchanged": True,
    "contexto_unchanged": True,
    "scope": [f"HU-0{i}" for i in range(1, 6)],
}
(root / "docs/evidencias/hu05-delivery-check.json").write_text(
    json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
)
print(
    "HU-05: 121 pruebas aprobadas, cero fallos/skips; credenciales originales conservadas y secretos fuera de Git."
)
