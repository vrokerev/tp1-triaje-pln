import json

import pytest
import test_inference as inference

from app.inference.normalization import NormalizationFailure, validate_output

env = inference.env
provider = inference.provider


def output(explanation):
    return json.dumps(
        dict(priority_level="LOW", priority_score=10, indicators=[], explanation=explanation)
    )


@pytest.mark.parametrize(
    "explanation",
    [
        "No requiere revisión humana. Requiere revisión humana.",
        "No es necesaria una revisión humana. Requiere revisión humana.",
        "Sin necesidad de revisión humana. Requiere revisión humana.",
        "No se requiere revisión. Requiere revisión humana.",
        "Es ficticio, no requiere revisar nada.",
        "Se sugiere revisar este texto.",
    ],
)
def test_v4_rejects_missing_review_requirement_or_explicit_contradiction(explanation):
    with pytest.raises(NormalizationFailure, match="NORMALIZATION_REVIEW_POLICY_INVALID"):
        validate_output(output(explanation), "Texto.", require_human_review=True)


def test_v4_accepts_provisional_recommendation_including_low_priority():
    result = validate_output(
        output("Con lo disponible, se sugiere menor urgencia. Requiere revisión humana."),
        "Texto.",
        require_human_review=True,
    )
    assert result.priority_level == "LOW"


def test_historical_outputs_remain_readable_without_v4_policy():
    assert validate_output(output("Ejemplo histórico."), "Texto.").priority_score == 10


@pytest.mark.parametrize(
    "explanation,expected",
    [
        ("Se sugiere menor urgencia. Requiere revisión humana.", "VALID"),
        ("No requiere revisión humana. Requiere revisión humana.", "INVALID"),
    ],
)
def test_review_policy_is_enforced_in_persisted_application_flow(
    env, provider, explanation, expected
):
    inference.configure(env, provider)
    provider.payload = {
        "id": "controlled-review",
        "model": "Phi-4-mini-instruct",
        "choices": [
            {
                "finish_reason": "stop",
                "message": {"role": "assistant", "content": output(explanation)},
            }
        ],
    }
    with inference.authenticated(env, "VERIFIER") as client:
        record = inference.create(client)
        result = inference.run(client, record)
        assert result.status_code == 200
        state = result.json()
        assert state["normalization_status"] == expected
        assert state["prompt_version"] == inference.prompt.VERSION
        if expected == "INVALID":
            assert state["normalization_error_code"] == "NORMALIZATION_REVIEW_POLICY_INVALID"
            assert state["priority_score"] is None
        assert len(provider.calls) == 1
