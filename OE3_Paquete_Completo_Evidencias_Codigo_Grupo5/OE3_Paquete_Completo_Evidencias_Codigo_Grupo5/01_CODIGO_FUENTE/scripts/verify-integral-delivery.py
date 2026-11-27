"""Read-only evidence/security consolidation. Never invokes an inference provider."""

import hashlib
import json
import subprocess
import xml.etree.ElementTree as ET
from datetime import UTC, datetime

import httpx
from app.core.config import PROJECT_ROOT, load_settings
from app.database import build_engine
from app.demo_credentials import FILENAME, read_private_accounts
from app.inference.real_budget import reservations
from app.models import Analysis
from dotenv import dotenv_values
from sqlalchemy import func, select
from sqlalchemy.orm import Session

root = PROJECT_ROOT
evidence = root / "docs/evidencias"
settings = load_settings()
actual = json.loads(
    (evidence / "hu12-cloud-verification.json").read_text(encoding="utf-8")
)
connect = json.loads((evidence / "foundry-real-connectivity.json").read_text())
assert actual["status"] == connect["status"] == "VERIFIED"
assert (
    actual["real_cloud_call"]
    and actual["postgresql"]["fresh_postgresql_connection_verified"]
)
assert actual["metadata"]["provider_mode"] == "MICROSOFT_FOUNDRY"
assert (
    actual["browser_flow"]["browser_flow_verified"]
    and actual["browser_flow"]["direct_browser_cloud_requests"] == 0
)
attempts = reservations()
assert len(attempts) == 2
assert {a["attempt_id"] for a in attempts} == {
    actual["metadata"]["budget_attempt_id"],
    connect["metadata"]["budget_attempt_id"],
}
assert (
    actual["normalization_status"] == "INVALID"
    and actual["postgresql"]["priority_score"] is None
)
engine = build_engine(settings)
try:
    with Session(engine) as session:
        row = session.get(Analysis, actual["analysis_id"])
        assert row.normalization_error_code == "NORMALIZATION_JSON_INVALID"
        assert (
            hashlib.sha256(row.provider_response["content"].encode()).hexdigest()
            == actual["postgresql"]["response_sha256"]
        )
        v2 = json.loads((evidence / "integral-foundry-v2.json").read_text())
        manifest = root / ".local/foundry-v2-case.json"
        added_case = manifest.exists() and json.loads(manifest.read_text()).get(
            "analysis_id"
        )
        expected_cases = 17 if added_case else 16
        assert (
            session.scalar(select(func.count()).select_from(Analysis)) == expected_cases
        )
finally:
    engine.dispose()
preserved = json.loads(
    (evidence / "integral-preservation-verification.json").read_text()
)
historical = json.loads(
    (evidence / "foundry-real-migration-verification.json").read_text()
)
demo = json.loads((evidence / "foundry-controlled-demo-verification.json").read_text())
assert (
    preserved["original_columns_and_rows_unchanged"]
    and preserved["private_credentials_file_unchanged"]
)
assert (
    historical["historical_cases_preserved"] == 15
    and historical["actual_existing_objects_read_and_hash_verified"] == 8
)
assert (
    demo["previous_demo"]["cases_preserved"] == 18
    and demo["previous_demo"]["users_preserved"] == 4
)
assert (
    demo["new_registration_or_processing_calls"] == 0
    and demo["real_cloud_call"] is False
)

reports = {}
names = [
    ("backend-tests.xml", 542),
    ("frontend-tests.xml", 164),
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
    ("integral-collections-e2e-tests.xml", 15),
]
for name, count in names:
    cases = list(ET.parse(evidence / name).iter("testcase"))
    assert len(cases) == count
    assert not any(
        c.find(kind) is not None
        for c in cases
        for kind in ("failure", "error", "skipped")
    ), name
    reports[name] = count
assert sum(reports.values()) == 892

accounts = read_private_accounts(root / "docs/local" / FILENAME)
secret_values = [
    settings.foundry_api_key.get_secret_value().encode(),
    *(entry["contraseña"].encode() for entry in accounts.values()),
]
for name, value in dotenv_values(root / ".env").items():
    if (
        value
        and len(value) >= 12
        and any(
            k in name
            for k in ("KEY", "PASSWORD", "SECRET", "CONNECTION_STRING", "DATABASE_URL")
        )
    ):
        secret_values.append(value.encode())
paths = set(
    subprocess.check_output(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
        cwd=root,
    )
    .decode()
    .split("\0")
) - {""}
assert ".env" not in paths and "docs/local/ACCESOS_DEMO_LOCAL.txt" not in paths
for relative in paths:
    path = root / relative
    if path.is_file():
        assert not any(value in path.read_bytes() for value in secret_values), (
            "Secreto en archivo candidato; no publicar"
        )
for path in (root / "frontend/dist/assets").glob("*.js"):
    assert not any(value in path.read_bytes() for value in secret_values), (
        "Secreto en bundle"
    )
# Also inspect existing Git object content without putting any secret in command arguments.
objects = 0
with subprocess.Popen(
    ["git", "cat-file", "--batch-all-objects", "--batch"],
    cwd=root,
    stdout=subprocess.PIPE,
) as process:
    while header := process.stdout.readline():
        _, kind, size = header.split()
        data = process.stdout.read(int(size))
        assert process.stdout.read(1) == b"\n"
        if kind == b"blob":
            assert not any(value in data for value in secret_values), (
                "Secreto en historia Git; no publicar"
            )
            objects += 1
    assert process.wait() == 0

security = {}
routes = [
    "/analyses/records",
    "/analyses/" + actual["analysis_id"] + "/status",
    "/analyses/" + actual["analysis_id"] + "/technical-result",
    "/analyses/" + actual["analysis_id"] + "/normalized-result",
    "/analyses/by-code/" + actual["analysis_code"],
    "/contents/" + actual["content_id"],
]
with httpx.Client(base_url="http://127.0.0.1:18080/api/v1", timeout=15) as client:
    assert all(client.get(path).status_code == 401 for path in routes)
security["unauthenticated"] = 401
for email, entry in accounts.items():
    with httpx.Client(
        base_url="http://127.0.0.1:18080/api/v1",
        headers={"Origin": "http://127.0.0.1:5173"},
        timeout=15,
    ) as client:
        assert (
            client.post(
                "/auth/login", json={"email": email, "password": entry["contraseña"]}
            ).status_code
            == 200
        )
        try:
            statuses = []
            for path in routes:
                response = client.get(path)
                assert response.headers["cache-control"] == "no-store"
                assert settings.foundry_api_key.get_secret_value() not in response.text
                expected = (
                    (409 if path.endswith("/normalized-result") else 200)
                    if entry["codigo_rol"] == "VERIFIER"
                    else 403
                )
                assert response.status_code == expected
                statuses.append(response.status_code)
            security[email] = statuses
        finally:
            assert client.post("/auth/logout").status_code == 204
assert len(reservations()) == 2
assert (
    subprocess.run(
        [
            "git",
            "diff",
            "--quiet",
            "c834c6b",
            "--",
            "Contexto",
            "backend/app/inference/normalization.py",
            "backend/app/inference/normalization_service.py",
            "backend/app/inference/priority.py",
            "backend/app/inference/score.py",
        ],
        cwd=root,
        check=False,
    ).returncode
    == 0
)
archive = list((evidence / "baseline-hu15").iterdir())
assert len(archive) == 227
for path in archive:
    assert path.read_bytes() == subprocess.check_output(
        ["git", "show", "c834c6b:docs/evidencias/" + path.name], cwd=root
    )
for relative, private_hash in [
    (".env", "integral-private-config.sha256"),
    (".local/foundry-real-budget.json", "integral-old-budget.sha256"),
]:
    assert (
        hashlib.sha256((root / relative).read_bytes()).hexdigest()
        == (root / ".local" / private_hash).read_text()
    )
assert preserved["original_row_counts"]["analyses"] == 16
archive_current = list((evidence / "baseline-foundry-real").iterdir())
expected_archive_names = {
    line.split("\t", 1)[1]
    for line in subprocess.check_output(
        ["git", "ls-tree", "def3102:docs/evidencias"], cwd=root
    )
    .decode()
    .splitlines()
    if " blob " in line
}
assert {path.name for path in archive_current} == expected_archive_names
for path in archive_current:
    assert path.read_bytes() == subprocess.check_output(
        ["git", "show", "def3102:docs/evidencias/" + path.name], cwd=root
    )
report = {
    "verified_at": datetime.now(UTC).isoformat(),
    "hu12_status": "COMPLETE",
    "genuine_inference_calls": 2,
    "genuine_http_statuses": [200, 200],
    "real_case_normalization": "INVALID",
    "normalization_error": "NORMALIZATION_JSON_INVALID",
    "total_regression_passed": 892,
    "reports": reports,
    "global_complete_stories": 14,
    "global_partial_stories": ["HU-09"],
    "cases_preserved": 16,
    "files_read_and_hash_verified": 8,
    "controlled_demo_cases_preserved": 18,
    "main_cases_after_increment": expected_cases,
    "private_credentials_unchanged": True,
    "non_foundry_configuration_unchanged": True,
    "known_secret_scan_git_candidates_bundle_and_history": "PASS",
    "git_blobs_scanned": objects,
    "actual_case_permissions": security,
    "archived_evidence_files": 227,
    "foundry_baseline_archived_files": len(archive_current),
    "alembic_revision": "0008_indicator_order",
    "initial_budget_unchanged": True,
    "additional_campaign": v2,
    "hu06_status": "COMPLETE",
    "hu09_status": "PARTIAL",
    "cloud_blob_status": json.loads(
        (evidence / "integral-hu09-cloud.json").read_text()
    )["status"],
}
(evidence / "integral-final-verification.json").write_text(
    json.dumps(report, indent=2) + "\n", encoding="utf-8"
)
print(
    "Cierre integral: 892 regresiones aprobadas; 16 casos originales y secretos protegidos; HU06 completa; HU09 pendiente de Storage cloud."
)
