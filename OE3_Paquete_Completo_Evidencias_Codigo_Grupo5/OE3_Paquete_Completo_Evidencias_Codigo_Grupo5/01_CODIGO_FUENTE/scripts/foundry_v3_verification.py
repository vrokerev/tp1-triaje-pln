"""Additional single-attempt campaign behind the existing explicit cloud verifier."""

import hashlib
import json
import os
import subprocess
import sys
from datetime import UTC, datetime

from app.core.config import PROJECT_ROOT, load_settings
from app.database import build_engine
from app.demo_credentials import FILENAME, read_private_accounts
from app.inference import prompt, real_budget
from app.inference.provider import FoundryAdapter
from app.models import Analysis
from sqlalchemy.orm import Session


def verify_v3():
    root = PROJECT_ROOT
    path = root / "docs/evidencias/integral-foundry-v3.json"
    manifest = root / ".local/foundry-v3-case.json"
    settings = load_settings()
    authorized = "--execute-authorized-inference" in sys.argv
    if not authorized:
        if path.exists() and json.loads(path.read_text()).get("real_cloud_call"):
            print("Evidencia v3 auténtica conservada. Sin nueva inferencia.")
            return
        path.write_text(
            json.dumps(
                {
                    "status": "AWAITING_ADDITIONAL_OWNER_AUTHORIZATION",
                    "prompt_version": prompt.VERSION,
                    "prompt_sha256": prompt.SHA256,
                    "real_cloud_call": False,
                    "maximum_additional_attempts": 1,
                },
                indent=2,
            )
            + "\n"
        )
        print(
            "Prompt v3 preparado; no se invocó Azure. Se requiere autorización adicional del titular."
        )
        return
    if prompt.VERSION != "tp1-triage-v3":
        raise SystemExit("El prompt activo no es v3; no reutilizar esta campaña histórica.")
    assert settings.environment == "development"
    assert settings.foundry_additional_budget == "tp1-triage-v3"
    assert settings.foundry_additional_consumption_approved
    assert (
        settings.foundry_endpoint.get_secret_value().rstrip("/")
        == "https://foundry-tp1-meneses.services.ai.azure.com/openai/v1"
    )
    assert settings.foundry_deployment == "Phi-4-mini-instruct"
    assert FoundryAdapter(settings).ready
    old_path, _ = real_budget.paths()
    old_bytes = old_path.read_bytes()
    v2_path = root / '.local/foundry-additional-tp1-triage-v2.json'
    v2_bytes = v2_path.read_bytes()
    assert len(real_budget.reservations()) == 2
    # Existing manifest permits read-only recapture, never a second POST after uncertainty.
    if not manifest.exists():
        assert real_budget.budget_error(settings) is None
    accounts = read_private_accounts(root / "docs/local" / FILENAME)
    email, entry = next(
        (email, entry)
        for email, entry in accounts.items()
        if entry["codigo_rol"] == "VERIFIER"
    )
    child_env = os.environ.copy()
    # API key stays in backend: do not pass it or other cloud credentials to Chromium.
    for key in list(child_env):
        if any(
            word in key.upper()
            for word in ("FOUNDRY", "AZURE", "BLOB", "CONNECTION_STRING")
        ):
            child_env.pop(key)
    child_env.update(
        PLAYWRIGHT_BROWSERS_PATH=str(root / ".local/playwright"),
        TP1_REAL_UI_AUTHORIZED="ONE_DELIBERATE_RUN",
        TP1_REAL_CASE_FILE=str(manifest),
        TP1_REAL_EMAIL=email,
        TP1_REAL_PASSWORD=entry["contraseña"],
        TP1_REAL_EVIDENCE_PREFIX="integral-foundry-v3",
        TP1_REAL_TEXT="TEXTO FICTICIO PARA ENSAYO DE TESIS V3. Un mensaje inventado anuncia la suspensión de clases de una institución ficticia sin identificar la fuente oficial. No es una noticia real. Se solicita únicamente priorizar su revisión humana.",
    )
    try:
        subprocess.run(
            [
                str(root / ".tools/node-v24.22.1-win-x64/node.exe"),
                "scripts/foundry-real-ui.cjs",
            ],
            cwd=root,
            env=child_env,
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=150,
        )
    except (subprocess.SubprocessError, OSError):
        path.write_text(
            json.dumps(
                {
                    "status": "BROWSER_FLOW_UNCONFIRMED_NO_RETRY",
                    "verified_at": datetime.now(UTC).isoformat(),
                    "real_cloud_call": False,
                    "additional_reserved_attempts": len(
                        real_budget.reservations(settings)
                    ),
                    "old_ledger_unchanged": old_path.read_bytes() == old_bytes,
                    "manifest_retained": manifest.exists(),
                    "note": "A reserved attempt may have reached the provider; never retry automatically.",
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        raise SystemExit(
            "Flujo v3 no confirmado; conservar manifiesto/presupuesto y no repetir inferencia."
        ) from None
    assert v2_path.read_bytes() == v2_bytes
    state = json.loads(manifest.read_text())
    assert (
        len(real_budget.reservations(settings)) == 1
        and old_path.read_bytes() == old_bytes
    )
    engine = build_engine(settings)
    try:
        with Session(engine) as session:
            row = session.get(Analysis, state["analysis_id"])
            received = row.inference_status == "RESPONSE_RECEIVED"
            assert prompt.VERSION == "tp1-triage-v3"
            if received:
                assert row.prompt_version == prompt.VERSION
                assert row.provider_metadata["provider_mode"] == "MICROSOFT_FOUNDRY"
            assert row.prompt_sha256 == prompt.SHA256
            report = {
                "status": "VERIFIED" if received else "FAILED_OR_UNCERTAIN_NO_RETRY",
                "verified_at": datetime.now(UTC).isoformat(),
                "real_cloud_call": received,
                "real_cloud_attempt_reserved": True,
                "additional_attempts": 1,
                "old_ledger_unchanged": True,
                "analysis_code": row.formal_code,
                "analysis_id": str(row.id),
                "prompt_version": row.prompt_version,
                "prompt_sha256": row.prompt_sha256,
                "transport_status": row.inference_status,
                "normalization_status": row.normalization_status,
                "normalization_error_code": row.normalization_error_code,
                "request_status": row.request_status,
                "priority_level": row.priority_level,
                "priority_score": row.priority_score,
                "response_sha256": hashlib.sha256(
                    row.provider_response["content"].encode()
                ).hexdigest()
                if row.provider_response
                else None,
                "metadata": row.provider_metadata,
                "fresh_postgresql_connection_verified": True,
                "browser": state,
            }
            if row.normalization_status == "VALID":
                assert row.request_status == "PERSISTED" and state["reload_preserved"]
            else:
                assert (
                    row.priority_score is None
                    and row.priority_level is None
                    and state["no_definitive_score"]
                )
            path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    finally:
        engine.dispose()
    print(
        "Campaña v3 registrada. Consultar transporte/normalización efectivos en evidencia; no se repitió la llamada."
    )


if __name__ == '__main__':
    verify_v3()
