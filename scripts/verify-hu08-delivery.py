"""HU-08 final quality summary; scan every Git candidate for known local secrets."""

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
    ("backend-tests.xml", 176),
    ("frontend-tests.xml", 51),
    ("e2e-tests.xml", 2),
    ("hu03-e2e-tests.xml", 8),
    ("hu04-e2e-tests.xml", 6),
    ("hu05-e2e-tests.xml", 6),
    ("hu06-e2e-tests.xml", 24),
    ("hu07-e2e-tests.xml", 10),
    ("hu08-e2e-tests.xml", 10),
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
            case for case in cases if "test_url_content" in case.get("classname", "")
        ]
        assert len(selected) == 71
        suites = ET.Element("testsuites", tests="71", failures="0", errors="0")
        suite = ET.SubElement(
            suites,
            "testsuite",
            name="HU-08 subset of complete backend run",
            tests="71",
            failures="0",
            errors="0",
        )
        suite.extend(selected)
        ET.indent(suites)
        ET.ElementTree(suites).write(
            root / "docs/evidencias/hu08-backend-tests.xml",
            encoding="utf-8",
            xml_declaration=True,
        )
evidence = {}
for path in (root / "docs/evidencias").glob("hu08-*.png"):
    evidence[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
assert len(evidence) == 8
report = {
    "verified_at": datetime.now(UTC).isoformat(),
    "scope": "HU-01..HU-08 (HU-06 remains partial)",
    "alembic_revision": "0003_url_origin",
    "reports": reports,
    "total_passed": sum(item["passed"] for item in reports.values()),
    "hu08_original_acceptance": {f"CA0{i}": "fulfilled" for i in range(1, 6)},
    "screenshots_sha256": evidence,
    "secret_scan": "all Git candidates scanned against private demo passwords and .env secrets; none detected",
    "previous_evidence": "baseline-hu07 preserves originals from commit 53e722e",
    "external_test_policy": "real controlled HTTP/TLS with numeric-IP test adapter and valid test CA; real isolated PostgreSQL; no public news dependency",
}
(root / "docs/evidencias/hu08-verificacion.json").write_text(
    json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
)
print(
    f"HU-08: {report['total_passed']} pruebas aprobadas; cinco criterios cumplidos, ocho capturas, candidatos Git sin secretos conocidos."
)
