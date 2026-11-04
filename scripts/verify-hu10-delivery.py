"""Final HU-10 evidence/secret scan. Context verified; HU-09 cloud criterion explicitly remains PARTIAL."""

import hashlib
import json
import subprocess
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
            for marker in (
                "PASSWORD",
                "KEY",
                "SECRET",
                "CONNECTION_STRING",
                "DATABASE_URL",
            )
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
    ("backend-tests.xml", 291),
    ("frontend-tests.xml", 74),
    ("e2e-tests.xml", 2),
    ("hu03-e2e-tests.xml", 8),
    ("hu04-e2e-tests.xml", 6),
    ("hu05-e2e-tests.xml", 6),
    ("hu06-e2e-tests.xml", 24),
    ("hu07-e2e-tests.xml", 10),
    ("hu08-e2e-tests.xml", 10),
    ("hu09-e2e-tests.xml", 10),
    ("hu10-e2e-tests.xml", 15),
]:
    cases = list(ET.parse(root / "docs/evidencias" / name).iter("testcase"))
    assert len(cases) == expected, f"Conteo inesperado en {name}"
    assert not any(
        case.find(kind) is not None
        for case in cases
        for kind in ("failure", "error", "skipped")
    ), f"Hay pendientes en {name}"
    reports[name] = {"passed": len(cases), "failed": 0, "skipped": 0}
    if name == "backend-tests.xml":
        selected = [
            case
            for case in cases
            if "test_content_context" in case.get("classname", "")
        ]
        assert len(selected) == 70
        suites = ET.Element("testsuites", tests="70", failures="0", errors="0")
        suite = ET.SubElement(
            suites,
            "testsuite",
            name="HU-10 subset of full backend run",
            tests="70",
            failures="0",
            errors="0",
        )
        suite.extend(selected)
        ET.indent(suites)
        ET.ElementTree(suites).write(
            root / "docs/evidencias/hu10-backend-tests.xml",
            encoding="utf-8",
            xml_declaration=True,
        )
screenshots = {
    path.name: hashlib.sha256(path.read_bytes()).hexdigest()
    for path in (root / "docs/evidencias").glob("hu10-*.png")
}
assert len(screenshots) == 10
assert (
    subprocess.run(
        ["git", "diff", "--quiet", "HEAD", "--", "docs/material-prueba/hu09"],
        cwd=root,
        check=False,
    ).returncode
    == 0
), "El material HU-09 no debe regenerarse en HU-10"
fixtures = {
    path.name: hashlib.sha256(path.read_bytes()).hexdigest()
    for path in (root / "docs/material-prueba/hu09").iterdir()
    if path.is_file()
}
report = {
    "verified_at": datetime.now(UTC).isoformat(),
    "story_status": "COMPLETE",
    "alembic_revision": "0004_file_metadata",
    "criteria": {f"CA0{i}": "fulfilled" for i in range(1, 5)},
    "hu09_status": "PARTIAL: CA02 Azure cloud remains unverified",
    "hu06_status": "PARTIAL",
    "reports": reports,
    "total_passed": sum(item["passed"] for item in reports.values()),
    "screenshots_sha256": screenshots,
    "reused_hu09_fixture_sha256": fixtures,
    "reused_hu09_material_unchanged": True,
    "secret_scan": "all Git candidates scanned against known private account and .env secrets; none detected",
    "external_test_policy": "actual Azurite, isolated PostgreSQL, controlled real HTTP/TLS, parsers/OCR and Chromium; HU-10 rollback test uses actual isolated SQL constraint failure; React HTTP doubles labelled unit-only",
    "no_cloud_claim": True,
}
(root / "docs/evidencias/hu10-verificacion.json").write_text(
    json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
)
print(
    f"HU-10 COMPLETA (HU-09 conserva Azure cloud pendiente): {report['total_passed']} pruebas aprobadas, 10 capturas y escaneo Git sin secretos conocidos."
)
