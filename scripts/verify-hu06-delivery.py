"""Verifica resultados y conservación sin confundir cobertura técnica con HU-06 DONE."""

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
    ("backend-tests.xml", 81),
    ("frontend-tests.xml", 29),
    ("e2e-tests.xml", 2),
    ("hu03-e2e-tests.xml", 8),
    ("hu04-e2e-tests.xml", 6),
    ("hu05-e2e-tests.xml", 6),
    ("hu06-e2e-tests.xml", 24),
]:
    cases = list(ET.parse(root / "docs/evidencias" / name).iter("testcase"))
    assert len(cases) == expected, f"Conteo inesperado: {name}"
    assert not any(
        case.find(kind) is not None
        for case in cases
        for kind in ("failure", "error", "skipped")
    ), f"Pruebas pendientes en {name}"
    reports[name] = {"passed": len(cases), "failed": 0, "skipped": 0}
preservation = subprocess.run(
    [sys.executable, str(root / "scripts/verify-hu06-preservation.py")],
    cwd=root,
    capture_output=True,
    check=False,
)
assert preservation.returncode == 0, (
    "No se pudo comprobar conservación de datos/credenciales"
)
demo = json.loads(
    (root / "docs/evidencias/hu05-demo-verification.json").read_text(encoding="utf-8")
)
assert len(demo["http_accounts"]) == len(demo["browser_accounts"]) == 4
assert demo["private_acl_verified"] and demo["private_file_ignored_and_untracked"]
(root / "docs/evidencias/hu06-demo-verification.json").write_text(
    json.dumps(
        {**demo, "hu06_data_and_credentials_preserved": True},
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
for view in (
    "inicio",
    "bandeja",
    "nuevo-analisis",
    "procesamiento",
    "resultado",
    "historial",
    "supervision",
    "administracion",
):
    for width in (390, 1280):
        path = root / f"docs/evidencias/hu06-{view}-{width}.png"
        assert path.is_file()
        captures.append(
            {
                "path": path.relative_to(root).as_posix(),
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            }
        )
summary = {
    "verified_at": datetime.now(UTC).isoformat(),
    "hu06_status": "PARTIAL",
    "reason": "E3 requires records/actions from a real Bandeja or Historial; future essential actions remain unimplemented by scope",
    "tests": reports,
    "total_passed": sum(r["passed"] for r in reports.values()),
    "screenshots": captures,
    "viewports": [360, 390, 768, 1280, 1440],
    "zoom_check": "720x480 CSS viewport at deviceScaleFactor 2: reflow equivalent only, not native browser zoom",
    "secrets_absent_from_git_files": True,
    "main_data_roles_relations_credentials_preserved": True,
    "contexto_unchanged": True,
}
(root / "docs/evidencias/hu06-delivery-check.json").write_text(
    json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
)
print(
    "HU-06 PARCIAL: 156 pruebas aprobadas; 16 capturas, credenciales/datos conservados y secretos excluidos."
)
