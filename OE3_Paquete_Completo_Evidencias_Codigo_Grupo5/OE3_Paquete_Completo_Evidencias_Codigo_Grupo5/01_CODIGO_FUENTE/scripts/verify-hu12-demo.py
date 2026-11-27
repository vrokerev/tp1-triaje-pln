"""Live isolated demonstration only: real FastAPI/PostgreSQL, explicitly controlled provider."""

import json
from datetime import UTC, datetime
from uuid import NAMESPACE_URL, uuid5

import httpx
from app.core.config import PROJECT_ROOT
from app.demo_credentials import FILENAME, read_private_accounts


def main():
    accounts = read_private_accounts(PROJECT_ROOT / "docs/local" / FILENAME)
    email, account = next(
        (email, account)
        for email, account in accounts.items()
        if account["codigo_rol"] == "VERIFIER"
    )
    cases = []
    with httpx.Client(
        base_url="http://127.0.0.1:18084/api/v1",
        headers={"Origin": "http://127.0.0.1:5176"},
        timeout=80,
    ) as client:
        assert (
            client.post(
                "/auth/login", json={"email": email, "password": account["contraseña"]}
            ).status_code
            == 200
        )
        try:
            for label, marker in [
                ("respuesta", "HU12_SLOW"),
                ("fallo", "HU12_FAIL"),
                ("pendiente", "HU12_SLOW"),
            ]:
                saved = client.post(
                    "/contents/text",
                    json={
                        "idempotency_key": str(
                            uuid5(NAMESPACE_URL, "hu12-controlled-demo/" + label)
                        ),
                        "raw_text": f"TEXTO FICTICIO ORIGINAL HU-12 ({label}). {marker}. No contiene datos personales ni representa una noticia verificada.",
                        "context_reason": "Demostración aislada con proveedor de prueba; no inferencia real.",
                    },
                )
                assert saved.status_code in (200, 201)
                record = saved.json()
                url = "/analyses/" + record["analysis_id"]
                before = client.get(url + "/status").json()
                assert before["provider_mode"] == "CONTROLLED_PROVIDER_TEST"
                if label != "pendiente":
                    response = client.post(url + "/run", json={})
                    assert response.status_code in (200, 502)
                state = client.get(url + "/status").json()
                assert (
                    state["transport_status"]
                    == {
                        "respuesta": "RESPONSE_RECEIVED",
                        "fallo": "FAILED",
                        "pendiente": "NOT_STARTED",
                    }[label]
                )
                assert (
                    record["analysis_code"] == state["analysis_code"]
                    and record["analysis_created_at"] == state["analysis_created_at"]
                )
                if label == "respuesta":
                    result = client.get(url + "/technical-result").json()
                    assert (
                        result["normalized"] is False
                        and "CONTROLADA" in result["unvalidated_output"]
                    )
                cases.append(
                    {
                        "fixture": label,
                        "analysis_code": record["analysis_code"],
                        "transport_status": state["transport_status"],
                        "request_status": state["request_status"],
                        "processing_url": "http://127.0.0.1:5176/procesamiento?contenido="
                        + record["content_id"],
                        "identity_preserved": True,
                        "metadata": state["metadata"],
                    }
                )
        finally:
            client.post("/auth/logout")
    report = {
        "verified_at": datetime.now(UTC).isoformat(),
        "provider_mode": "CONTROLLED_PROVIDER_TEST",
        "real_cloud_call": False,
        "scope": "Isolated live PostgreSQL + HTTP provider double; main data untouched",
        "cases": cases,
    }
    (PROJECT_ROOT / "docs/evidencias/hu12-demo-verification.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    print(
        "Demo HU-12 aislada: respuesta, fallo y caso pendiente verificados. Proveedor controlado; sin llamada cloud."
    )


if __name__ == "__main__":
    try:
        main()
    except Exception:  # noqa: BLE001 -- Do not reveal private login values in diagnostic traces.
        raise SystemExit(
            "Demostración no verificada; revisar servicios aislados, sin mostrar credenciales."
        ) from None
