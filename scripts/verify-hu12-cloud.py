"""No cloud call by default. An explicit execution flag PLUS configured approval is required."""

import json
import sys
from datetime import UTC, datetime
from uuid import uuid4

import httpx
from app.core.config import PROJECT_ROOT, load_settings
from app.demo_credentials import FILENAME, read_private_accounts
from app.inference.provider import FoundryAdapter


def main():
    settings = load_settings()
    provider = FoundryAdapter(settings)
    report = {
        "verified_at": datetime.now(UTC).isoformat(),
        "service": "Microsoft Foundry",
        "selected_model": settings.foundry_model,
        "status": "NOT_EXECUTED",
        "real_cloud_call": False,
        "reason": "Requires genuine configured endpoint/deployment/key, verified limits and explicit consumption authorization.",
        "configuration_ready": provider.ready,
        "missing_configuration": [
            name.upper()
            for name in (
                "foundry_endpoint",
                "foundry_api_key",
                "foundry_deployment",
                "foundry_context_tokens",
                "foundry_deployment_max_output_tokens",
                "foundry_consumption_approved",
            )
            if not getattr(settings, name)
        ],
    }
    if "--execute-authorized-inference" in sys.argv:
        if not provider.ready or settings.environment != "development":
            raise SystemExit(
                "Prueba cloud bloqueada: falta configuración o autorización explícita local."
            )
        accounts = read_private_accounts(PROJECT_ROOT / "docs/local" / FILENAME)
        email, entry = next(
            (email, entry)
            for email, entry in accounts.items()
            if entry["codigo_rol"] == "VERIFIER"
        )
        with httpx.Client(
            base_url="http://127.0.0.1:18080/api/v1",
            headers={"Origin": "http://127.0.0.1:5173"},
            timeout=80,
        ) as client:
            assert (
                client.post(
                    "/auth/login",
                    json={"email": email, "password": entry["contraseña"]},
                ).status_code
                == 200
            )
            try:
                saved = client.post(
                    "/contents/text",
                    json={
                        "raw_text": "TEXTO FICTICIO ORIGINAL HU-12. Una publicación inventada anuncia una feria de lectura sin fuente verificable. Requiere revisión humana; no contiene datos personales.",
                        "idempotency_key": str(uuid4()),
                        "context_reason": "Prueba cloud autorizada; material ficticio original.",
                    },
                )
                assert saved.status_code == 201
                case = saved.json()
                before = client.get(
                    "/analyses/" + case["analysis_id"] + "/status"
                ).json()
                assert (
                    before["provider_mode"] == "MICROSOFT_FOUNDRY"
                    and before["integration_ready"]
                )
                response = client.post(
                    "/analyses/" + case["analysis_id"] + "/run", json={}
                )
                state = client.get(
                    "/analyses/" + case["analysis_id"] + "/status"
                ).json()
                report.update(
                    status="VERIFIED"
                    if response.status_code == 200
                    and state["transport_status"] == "RESPONSE_RECEIVED"
                    else "FAILED",
                    real_cloud_call=True,
                    analysis_code=case["analysis_code"],
                    transport_status=state["transport_status"],
                    model_name=state["model_name"],
                    prompt_version=state["prompt_version"],
                    metadata=state["metadata"],
                    identity_preserved=state["analysis_code"] == case["analysis_code"]
                    and state["analysis_created_at"] == case["analysis_created_at"],
                )
            finally:
                client.post("/auth/logout")
    (PROJECT_ROOT / "docs/evidencias/hu12-cloud-verification.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    print(
        "Foundry auténtico:",
        report["status"],
        "(sin credenciales ni texto en evidencia).",
    )


if __name__ == "__main__":
    try:
        main()
    except Exception:  # noqa: BLE001 -- Never print private HTTP/settings parameters.
        raise SystemExit(
            "Verificación cloud no completada; revisar configuración y servicios sin mostrar secretos."
        ) from None
