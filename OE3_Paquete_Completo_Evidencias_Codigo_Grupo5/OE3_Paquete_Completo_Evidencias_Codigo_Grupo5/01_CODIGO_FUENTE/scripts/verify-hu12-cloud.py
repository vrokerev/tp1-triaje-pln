"""No cloud call by default. An explicit execution flag PLUS configured approval is required."""

import asyncio
import hashlib
import json
import os
import subprocess
import sys
from datetime import UTC, datetime
from uuid import uuid4

import httpx
from app.core.config import PROJECT_ROOT, load_settings
from app.demo_credentials import FILENAME, read_private_accounts
from app.inference.provider import FoundryAdapter, ProviderFailure
from app.inference.real_budget import reservations


def main():
    if "--prompt-v2" in sys.argv:
        from foundry_v2_verification import verify_v2

        verify_v2()
        return
    settings = load_settings()
    provider = FoundryAdapter(settings)
    evidence = PROJECT_ROOT / "docs/evidencias/hu12-cloud-verification.json"
    if "--execute-authorized-inference" not in sys.argv and evidence.exists():
        previous = json.loads(evidence.read_text(encoding="utf-8"))
        if previous.get("real_cloud_call"):
            print("Evidencia auténtica conservada; no se ejecutó otra inferencia.")
            return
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
    if "--execute-authorized-inference" in sys.argv and (
        "--connectivity-only" in sys.argv or "--from-browser" in sys.argv
    ):
        execute_real(settings, provider)
        return
    if "--execute-authorized-inference" in sys.argv:
        if settings.foundry_real_call_limit is not None:
            raise SystemExit(
                "Use --connectivity-only o --from-browser con el límite autorizado; no se creó otro caso."
            )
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
                    normalization_status=state["normalization_status"],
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


def execute_real(settings, provider):
    if (
        not provider.ready
        or settings.environment != "development"
        or settings.foundry_real_call_limit != 2
    ):
        raise SystemExit(
            "Falta autorización/configuración o límite persistente de dos invocaciones."
        )
    if (
        settings.foundry_endpoint.get_secret_value().rstrip("/")
        != "https://foundry-tp1-meneses.services.ai.azure.com/openai/v1"
        or settings.foundry_deployment != "Phi-4-mini-instruct"
    ):
        raise SystemExit(
            "La configuración no coincide con el recurso/deployment autorizado."
        )
    if "--connectivity-only" in sys.argv:
        path = PROJECT_ROOT / "docs/evidencias/foundry-real-connectivity.json"
        if path.exists():
            print(
                "Conectividad ya registrada. No se repite una inferencia automáticamente."
            )
            return
        report = {
            "verified_at": datetime.now(UTC).isoformat(),
            "provider_mode": provider.mode,
            "deployment": settings.foundry_deployment,
            "real_cloud_call": True,
        }
        try:
            small = settings.model_copy(update={"foundry_max_output_tokens": 128})
            reply = asyncio.run(
                FoundryAdapter(small).infer(
                    [{"role": "user", "content": "Responde únicamente: CONEXION_OK"}]
                )
            )
            report.update(
                status="VERIFIED" if not reply.error else "INCOMPLETE",
                metadata=reply.metadata,
                output_sha256=hashlib.sha256(reply.output.encode()).hexdigest(),
                usable_content=bool(reply.output.strip()),
                connection_marker_received=reply.output.strip() == "CONEXION_OK",
            )
        except ProviderFailure as failure:
            report.update(
                status="FAILED", error_code=failure.code, metadata=failure.metadata
            )
        report["reserved_real_attempts"] = len(reservations())
        path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(
            "Conectividad auténtica:",
            report["status"],
            "; intentos reservados:",
            report["reserved_real_attempts"],
        )
        return
    accounts = read_private_accounts(PROJECT_ROOT / "docs/local" / FILENAME)
    email, entry = next(
        (email, entry)
        for email, entry in accounts.items()
        if entry["codigo_rol"] == "VERIFIER"
    )
    case_file = PROJECT_ROOT / ".local/foundry-real-case.json"
    if not case_file.exists() and provider.budget_error():
        raise SystemExit("Límite agotado; no se creó ni procesó otro caso.")
    env = {
        k: v
        for k, v in os.environ.items()
        if not k.startswith("FOUNDRY_")
        and k
        not in {"DATABASE_URL", "AZURITE_CONNECTION_STRING", "BLOB_CONNECTION_STRING"}
    }
    env.update(
        TP1_REAL_UI_AUTHORIZED="ONE_DELIBERATE_RUN",
        TP1_REAL_EMAIL=email,
        TP1_REAL_PASSWORD=entry["contraseña"],
        TP1_REAL_CASE_FILE=str(case_file),
        PLAYWRIGHT_BROWSERS_PATH=str(PROJECT_ROOT / ".local/playwright"),
    )
    result = subprocess.run(
        [
            str(PROJECT_ROOT / ".tools/node-v24.22.1-win-x64/node.exe"),
            str(PROJECT_ROOT / "scripts/foundry-real-ui.cjs"),
        ],
        cwd=PROJECT_ROOT,
        env=env,
        capture_output=True,
        timeout=180,
        check=False,
    )
    if result.returncode:
        raise SystemExit(
            "Recorrido real incompleto; no se repite. Revisar el estado privado y las consultas seguras."
        )
    case = json.loads(case_file.read_text(encoding="utf-8"))
    with httpx.Client(
        base_url="http://127.0.0.1:18080/api/v1",
        headers={"Origin": "http://127.0.0.1:5173"},
        timeout=20,
    ) as client:
        assert (
            client.post(
                "/auth/login", json={"email": email, "password": entry["contraseña"]}
            ).status_code
            == 200
        )
        try:
            state = client.get("/analyses/" + case["analysis_id"] + "/status").json()
            from app.database import build_engine
            from app.models import Analysis
            from sqlalchemy.orm import Session

            engine = build_engine(settings)
            try:
                with Session(engine) as session:
                    row = session.get(Analysis, case["analysis_id"])
                    assert row.formal_code == case[
                        "analysis_code"
                    ] and row.created_at == datetime.fromisoformat(
                        case["analysis_created_at"]
                    )
                    assert row.provider_name == "MICROSOFT_FOUNDRY"
                    raw = (
                        row.provider_response.get("content", "")
                        if row.provider_response
                        else ""
                    )
                    proof = {
                        "response_sha256": hashlib.sha256(raw.encode()).hexdigest()
                        if raw
                        else None,
                        "provider_name": row.provider_name,
                        "deployment": row.deployment_name,
                        "requested_at": row.started_at.isoformat()
                        if row.started_at
                        else None,
                        "received_at": row.provider_responded_at.isoformat()
                        if row.provider_responded_at
                        else None,
                        "request_status": row.request_status,
                        "normalization_status": row.normalization_status,
                        "normalization_error_code": row.normalization_error_code,
                        "priority_level": row.priority_level,
                        "priority_score": row.priority_score,
                        "fresh_postgresql_connection_verified": True,
                    }
            finally:
                engine.dispose()
            report = {
                "verified_at": datetime.now(UTC).isoformat(),
                "service": "Microsoft Foundry",
                "status": "VERIFIED"
                if state["transport_status"] == "RESPONSE_RECEIVED"
                else "FAILED",
                "real_cloud_call": True,
                "selected_model": settings.foundry_model,
                "analysis_id": case["analysis_id"],
                "analysis_code": case["analysis_code"],
                "content_id": case["content_id"],
                "transport_status": state["transport_status"],
                "normalization_status": state["normalization_status"],
                "model_name": state["model_name"],
                "prompt_version": state["prompt_version"],
                "metadata": state["metadata"],
                "identity_preserved": case["identity_preserved"],
                "browser_flow": case,
                "postgresql": proof,
                "reserved_real_attempts": len(reservations()),
            }
            (PROJECT_ROOT / "docs/evidencias/hu12-cloud-verification.json").write_text(
                json.dumps(report, indent=2) + "\n", encoding="utf-8"
            )
            print(
                "Foundry auténtico:",
                report["status"],
                "; normalización:",
                state["normalization_status"],
                "; intentos reservados:",
                report["reserved_real_attempts"],
            )
        finally:
            client.post("/auth/logout")


if __name__ == "__main__":
    try:
        main()
    except Exception:  # noqa: BLE001 -- Never print private HTTP/settings parameters.
        raise SystemExit(
            "Verificación cloud no completada; revisar configuración y servicios sin mostrar secretos."
        ) from None
