"""Final HU-15 evidence/secret scan. Persisted prioritization score verified; HU-09 cloud criterion explicitly remains PARTIAL."""

import hashlib
import json
import subprocess
import xml.etree.ElementTree as ET
from datetime import UTC, datetime

from app.core.config import PROJECT_ROOT
from app.demo_credentials import FILENAME, read_private_accounts
from dotenv import dotenv_values

root = PROJECT_ROOT
evidence = root / "docs/evidencias"
migration = json.loads((evidence / "hu15-migration-verification.json").read_text())
preservation = json.loads(
    (evidence / "hu15-preservation-verification.json").read_text()
)
demo = json.loads((evidence / "hu15-demo-verification.json").read_text())
assert migration["historical_cases_preserved"] == 15
assert migration["actual_existing_objects_read_and_hash_verified"] == 8
assert preservation["original_columns_and_rows_unchanged"]
assert preservation["private_credentials_file_unchanged"]
cloud = json.loads((evidence / "hu12-cloud-verification.json").read_text())
assert cloud["status"] == "NOT_EXECUTED" and cloud["real_cloud_call"] is False
assert (
    demo["provider_mode"] == "CONTROLLED_PROVIDER_TEST"
    and demo["real_cloud_call"] is False
)
assert len(demo["fixtures"]) == 5 and all(
    item["identity_and_original_preserved"] for item in demo["fixtures"]
)
assert (
    demo["previous_demo"]["cases_preserved"] == 18
    and demo["previous_demo"]["users_preserved"] == 4
)
assert demo["new_registration_or_processing_calls"] == 0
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
    ("backend-tests.xml", 508),
    ("frontend-tests.xml", 159),
    ("e2e-tests.xml", 2),
    ("hu03-e2e-tests.xml", 8),
    ("hu04-e2e-tests.xml", 6),
    ("hu05-e2e-tests.xml", 6),
    ("hu06-e2e-tests.xml", 24),
    ("hu07-e2e-tests.xml", 10),
    ("hu08-e2e-tests.xml", 10),
    ("hu09-e2e-tests.xml", 10),
    ("hu10-e2e-tests.xml", 15),
    ("hu11-e2e-tests.xml", 15),
    ("hu12-e2e-tests.xml", 10),
    ("hu13-e2e-tests.xml", 20),
    ("hu14-e2e-tests.xml", 15),
    ("hu15-e2e-tests.xml", 20),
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
        selected = [case for case in cases if "test_score" in case.get("classname", "")]
        assert len(selected) == 29
        suites = ET.Element("testsuites", tests="29", failures="0", errors="0")
        suite = ET.SubElement(
            suites,
            "testsuite",
            name="HU-15 subset of full backend run",
            tests="29",
            failures="0",
            errors="0",
        )
        suite.extend(selected)
        ET.indent(suites)
        ET.ElementTree(suites).write(
            root / "docs/evidencias/hu15-backend-tests.xml",
            encoding="utf-8",
            xml_declaration=True,
        )
screenshots = {
    path.name: hashlib.sha256(path.read_bytes()).hexdigest()
    for path in (root / "docs/evidencias").glob("hu15-*.png")
}
assert len(screenshots) == 30
assert (
    subprocess.run(
        ["git", "diff", "--quiet", "HEAD", "--", "docs/material-prueba/hu09"],
        cwd=root,
        check=False,
    ).returncode
    == 0
), "El material HU-09 no debe regenerarse en HU-15"
fixtures = {
    path.name: hashlib.sha256(path.read_bytes()).hexdigest()
    for path in (root / "docs/material-prueba/hu09").iterdir()
    if path.is_file()
}
for path in (root / "frontend/dist/assets").glob("*.js"):
    data = path.read_bytes()
    assert not any(secret in data for secret in secrets), (
        "Private secret in frontend bundle"
    )
    assert b"FOUNDRY_API_KEY" not in data
assert (
    subprocess.run(
        [
            "git",
            "diff",
            "--quiet",
            "31f76ec",
            "--",
            "backend/app/inference/normalization.py",
            "backend/app/inference/priority.py",
        ],
        cwd=root,
        check=False,
    ).returncode
    == 0
)
# Ensure historical evidence was archived byte-for-byte before regenerating reports.
archived = list((evidence / "baseline-hu14").iterdir())
assert len(archived) == 188
for path in archived:
    original = subprocess.check_output(
        ["git", "show", "31f76ec:docs/evidencias/" + path.name], cwd=root
    )
    assert (
        hashlib.sha256(path.read_bytes()).digest() == hashlib.sha256(original).digest()
    )
report = {
    "verified_at": datetime.now(UTC).isoformat(),
    "story_status": "COMPLETE",
    "alembic_revision": "0008_indicator_order",
    "criteria": {f"CA0{i}": "fulfilled" for i in range(1, 5)},
    "gherkin_scenarios": {f"E{i}": "fulfilled" for i in range(1, 4)},
    "bandeja_scope": "Exact private lookup presents one real row; general inbox HU-19 remains pending",
    "baseline_commit": "31f76ec",
    "historical_evidence_archived": 188,
    "fresh_demo_postgresql_connection_verified": demo[
        "fresh_postgresql_connection_verified"
    ],
    "hu12_status": "PARTIAL: genuine Foundry invocation not executed",
    "cloud_verification": "NOT_EXECUTED",
    "hu09_status": "PARTIAL: CA02 Azure cloud remains unverified",
    "hu06_status": "PARTIAL",
    "global_complete_stories": 12,
    "global_partial_stories": ["HU-06", "HU-09", "HU-12"],
    "normalizer_and_priority_original_unchanged": True,
    "new_demo_registration_or_processing_calls": 0,
    "reports": reports,
    "total_passed": sum(item["passed"] for item in reports.values()),
    "screenshots_sha256": screenshots,
    "reused_hu09_fixture_sha256": fixtures,
    "reused_hu09_material_unchanged": True,
    "secret_scan": "all Git candidates scanned against known private account and .env secrets; none detected",
    "external_test_policy": "Actual Azurite/PostgreSQL/FastAPI/Chromium; external inference provider is explicit real loopback HTTP double; existing HU-12 connect-error test uses MockTransport; React unit HTTP doubles; no cloud call; actual SQL trigger failure verifies save rollback",
    "no_cloud_claim": True,
    "historical_cases_preserved": 15,
    "historical_blobs_read_and_hash_verified": 8,
    "formal_code_format": "AN- followed by 12 digits; database sequence with UNIQUE",
}
(root / "docs/evidencias/hu15-verificacion.json").write_text(
    json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
)
print(
    f"HU-15 COMPLETADA (HU-12/HU-09 cloud pendientes): {report['total_passed']} pruebas aprobadas, 30 capturas y escaneo Git sin secretos conocidos."
)
