import json

import pytest
import test_inference as inference
from sqlalchemy.orm import Session

from app.contents.context import CONTEXT_LIMITS
from app.inference.normalization import NormalizationFailure, validate_output
from app.models import Analysis

env = inference.env
provider = inference.provider
SOURCE = "Un mensaje anónimo anuncia un corte de agua sin fuente oficial."
CONTEXT = dict.fromkeys(CONTEXT_LIMITS)
CONTEXT["context_origin"] = "Fuente ficticia"
OUTPUT = dict(
    priority_level="HIGH",
    priority_score=90,
    indicators=[],
    explanation="Podría requerir atención prioritaria por su alcance. Requiere revisión humana.",
)


def reply(content):
    return {
        "model": "Phi-4-mini-instruct",
        "id": "controlled-contract",
        "choices": [
            {"finish_reason": "stop", "message": {"role": "assistant", "content": content}}
        ],
    }


def test_exact_echo_is_input_metadata_without_changing_analysis():
    raw = json.dumps(dict(OUTPUT, unverified_context=CONTEXT))
    result = validate_output(raw, SOURCE, expected_context=CONTEXT, require_human_review=True)
    assert result.model_dump() == OUTPUT


@pytest.mark.parametrize(
    "echo",
    [
        None,
        {},
        {**CONTEXT, "context_origin": "inventada"},
        {**CONTEXT, "extra": None},
        {**CONTEXT, "context_origin": True},
    ],
)
def test_context_echo_cannot_change_or_spoof_the_input(echo):
    with pytest.raises(NormalizationFailure, match="NORMALIZATION_CONTEXT_MISMATCH"):
        validate_output(
            json.dumps(dict(OUTPUT, unverified_context=echo)), SOURCE, expected_context=CONTEXT
        )


def test_unknown_output_fields_are_still_rejected():
    with pytest.raises(NormalizationFailure, match="NORMALIZATION_CONTRACT_INVALID"):
        validate_output(
            json.dumps(dict(OUTPUT, unverified_context=CONTEXT, unexpected=True)),
            SOURCE,
            expected_context=CONTEXT,
        )


def test_phi4_context_fields_from_original_case_are_rejected_even_when_null():
    raw = json.dumps(
        {
            **OUTPUT,
            "context_origin": None,
            "context_author": None,
            "context_channel": None,
            "context_reason": None,
        }
    )
    with pytest.raises(NormalizationFailure, match="NORMALIZATION_CONTRACT_INVALID"):
        validate_output(raw, SOURCE, expected_context=CONTEXT, require_human_review=True)


def test_v8_prompt_separates_disinformation_risk_from_incident_severity():
    from app.inference import prompt

    assert prompt.VERSION == "tp1-triage-v8"
    assert "no debe etiquetarse como desinformación" in prompt.TASK
    assert "context_origin" in prompt.TASK


@pytest.mark.parametrize("mode", ["text", "json_object", "json_schema"])
def test_response_format_is_explicit_in_provider_request(env, provider, mode):
    inference.configure(env, provider, foundry_response_format=mode)
    provider.payload = reply(json.dumps(OUTPUT))
    with inference.authenticated(env, "VERIFIER") as client:
        response = inference.run(client, inference.create(client, raw=SOURCE))
        assert response.json()["normalization_status"] == "VALID"
    body = provider.calls[0]["body"]
    if mode == "text":
        assert "response_format" not in body
    elif mode == "json_object":
        assert body["response_format"] == {"type": "json_object"}
    else:
        assert body["response_format"]["json_schema"]["strict"] is True
        assert body["response_format"]["json_schema"]["schema"]["additionalProperties"] is False


@pytest.mark.parametrize("kind", ["echo", "plain", "rejected", "filtered"])
def test_all_provider_outcomes_have_readable_application_state(env, provider, kind):
    inference.configure(env, provider)
    raw = json.dumps(dict(OUTPUT, unverified_context=CONTEXT) if kind == "echo" else OUTPUT)
    if kind in ("rejected", "filtered"):
        provider.status = 400
        provider.payload = {
            "error": {
                "code": "content_filter" if kind == "filtered" else "BadRequest",
                "message": "PRIVATE_PROVIDER_BODY_DO_NOT_FORWARD",
            }
        }
    else:
        provider.payload = reply("```json\n" + raw + "\n```")
    with inference.authenticated(env, "VERIFIER") as client:
        record = inference.create(client, raw=SOURCE)
        response = inference.run(client, record)
        state = response.json()
        assert state["requires_human_review"] is True
        assert state["analysis_code"] == record["analysis_code"]
        if kind in ("echo", "plain"):
            assert response.status_code == 200
            assert state["application_status"] == "ANALYZED"
            result = client.get(
                f"/api/v1/analyses/{record['analysis_id']}/normalized-result"
            ).json()
            assert result["requires_human_review"] is True
            assert result["priority_score"] == 90
            with Session(env[0]) as db:
                row = db.get(Analysis, record["analysis_id"])
                assert row.provider_response["content"] == "```json\n" + raw + "\n```"
        else:
            assert response.status_code == 502
            assert state["application_status"] == "MANUAL_REVIEW_REQUIRED"
            assert state["priority_score"] is None and state["priority_level"] is None
            assert state["error_code"] == (
                "PROVIDER_CONTENT_FILTER" if kind == "filtered" else "PROVIDER_REJECTED"
            )
            assert "PRIVATE_PROVIDER_BODY" not in response.text
            with Session(env[0]) as db:
                row = db.get(Analysis, record["analysis_id"])
                assert row.provider_response is None
                assert "PRIVATE_PROVIDER_BODY" not in json.dumps(row.provider_metadata)
        assert len(provider.calls) == 1


def test_normalized_result_returns_provider_indicators_and_literal_evidence(env, provider):
    inference.configure(env, provider)
    indicator = {
        "indicator_type": "FUENTE_NO_VERIFICADA",
        "severity": "MEDIUM",
        "evidence_text": SOURCE,
    }
    provider.payload = reply(json.dumps(dict(
        priority_level="HIGH",
        priority_score=90,
        indicators=[indicator],
        explanation="La afirmación requiere atención por ausencia de fuente. Requiere revisión humana.",
    )))
    with inference.authenticated(env, "VERIFIER") as client:
        record = inference.create(client, raw=SOURCE)
        response = inference.run(client, record)
        assert response.status_code == 200, response.text
        result = client.get(f"/api/v1/analyses/{record['analysis_id']}/normalized-result")
        assert result.status_code == 200
        assert result.json()["indicators"] == [indicator]
        assert result.json()["explanation"].startswith("La afirmación requiere atención")
