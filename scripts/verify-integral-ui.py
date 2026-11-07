"""Read-only browser review with existing private accounts, never cloud credentials."""

import json
import os
import subprocess

from app.core.config import PROJECT_ROOT
from app.demo_credentials import FILENAME, read_private_accounts

root = PROJECT_ROOT
accounts = read_private_accounts(root / "docs/local" / FILENAME)
email, account = next(
    (email, entry)
    for email, entry in accounts.items()
    if entry["codigo_rol"] == "VERIFIER"
)
environment = os.environ.copy()
for key in list(environment):
    if any(
        word in key.upper()
        for word in (
            "FOUNDRY",
            "AZURE",
            "BLOB",
            "PASSWORD",
            "DATABASE_URL",
            "CONNECTION_STRING",
        )
    ):
        environment.pop(key)
manifest = root / ".local/foundry-v2-case.json"
new_case = manifest.exists() and json.loads(manifest.read_text()).get("analysis_id")
environment.update(
    PLAYWRIGHT_BROWSERS_PATH=str(root / ".local/playwright"),
    TP1_REVIEW_EMAIL=email,
    TP1_REVIEW_PASSWORD=account["contraseña"],
    TP1_EXPECTED_MAIN="17" if new_case else "16",
)
raise SystemExit(
    subprocess.run(
        [
            str(root / ".tools/node-v24.22.1-win-x64/node.exe"),
            "scripts/verify-integral-ui.cjs",
        ],
        check=False,
        cwd=root,
        env=environment,
    ).returncode
)
