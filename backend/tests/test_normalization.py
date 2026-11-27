"""HU-13 pure schema tests and real PostgreSQL/FastAPI with controlled HTTP provider."""

import copy
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from uuid import uuid4

import pytest
import test_inference as inference
from fastapi.testclient import TestClient
from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.inference.normalization import LABELS, VERSION, NormalizationFailure, validate_output
from app.models import Analysis, RiskIndicator, User

env = inference.env
storage_env = inference.storage_env
provider = inference.provider
SOURCE = "TEXTO FICTICIO HU-13. Evidencia literal para revisar, sin conclusión factual."
VALID = {
    "priority_level": "HIGH",
    "priority_score": 83,
    "indicators": [
        {
            "indicator_type": "CONTROLLED_TEST",
            "severity": "MEDIUM",
            "evidence_text": "Evidencia literal para revisar",
        }
    ],
    "explanation": "Ejemplo ficticio controlado para revisión humana.",
}


@pytest.mark.parametrize("level", ["LOW", "MEDIUM", "HIGH"])
@pytest.mark.parametrize("score", [0, 100])
def test_strict_valid_levels_and_score_boundaries(level, score):
    result = validate_output(
        json.dumps(dict(VALID, priority_level=level, priority_score=score)), SOURCE
    )
    assert result.priority_level == level and result.priority_score == score
    assert LABELS[level] in ("Baja", "Media", "Alta")


@pytest.mark.parametrize(
    "score",
    [-1, 101, 1.5, 1.0, "50", True, False, None, [], {}, float("nan"), float("inf"), -float("inf")],
)
def test_score_rejects_coercions_and_nonfinite(score):
    with pytest.raises(NormalizationFailure):
        validate_output(json.dumps(dict(VALID, priority_score=score)), SOURCE)


@pytest.mark.parametrize("level", ["ALTA", "Alta", "high", " HIGH", "URGENT", "", None, 1, True])
def test_unknown_priorities_not_repaired(level):
    with pytest.raises(NormalizationFailure):
        validate_output(json.dumps(dict(VALID, priority_level=level)), SOURCE)


@pytest.mark.parametrize("field", list(VALID))
def test_required_fields(field):
    value = copy.deepcopy(VALID)
    del value[field]
    with pytest.raises(NormalizationFailure):
        validate_output(json.dumps(value), SOURCE)


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "not JSON",
        "```json\n{}\n```",
        "{} trailing",
        "{",
        "[]",
        "null",
        "true",
        '"text"',
        '{"priority_score":1,"priority_score":2}',
        '{"a":{"x":1,"x":2}}',
        "[" * 20 + "]" * 20,
        " " * 32769,
    ],
)
def test_invalid_ambiguous_or_oversize_json(raw):
    with pytest.raises(NormalizationFailure):
        validate_output(raw, SOURCE)


@pytest.mark.parametrize("language,newline", [("json", "\n"), ("", "\n"), ("json", "\r\n")])
def test_exact_markdown_envelope_keeps_same_validated_values(language, newline):
    raw = json.dumps(VALID, ensure_ascii=False)
    fenced = f"```{language}{newline}{raw}{newline}```"
    assert validate_output(fenced, SOURCE) == validate_output(raw, SOURCE)


@pytest.mark.parametrize(
    "template",
    ["Respuesta: ```json\n%s\n```", "```json\n%s\n```\nFin", "```python\n%s\n```",
     "```json\n%s\n```\n```json\n{}\n```", "```json\n%s", "```json\n%s trailing\n```"],
)
def test_markdown_does_not_allow_prose_multiple_blocks_or_broken_json(template):
    with pytest.raises(NormalizationFailure):
        validate_output(template % json.dumps(VALID), SOURCE)


@pytest.mark.parametrize("score", [True, "10", 101])
def test_markdown_still_rejects_invalid_fields(score):
    raw = json.dumps(dict(VALID, priority_score=score))
    with pytest.raises(NormalizationFailure):
        validate_output(f"```json\n{raw}\n```", SOURCE)


def test_markdown_still_rejects_duplicate_keys_and_invented_evidence():
    duplicate = json.dumps(VALID)[:-1] + ', "priority_score":10}'
    with pytest.raises(NormalizationFailure, match="NORMALIZATION_DUPLICATE_KEYS"):
        validate_output(f"```json\n{duplicate}\n```", SOURCE)
    invented = copy.deepcopy(VALID)
    invented["indicators"][0]["evidence_text"] = "Invented evidence absent from the original"
    with pytest.raises(NormalizationFailure, match="NORMALIZATION_EVIDENCE_MISMATCH"):
        validate_output("```json\n" + json.dumps(invented) + "\n```", SOURCE)


@pytest.mark.parametrize(
    "changes",
    [
        {"extra": "unexpected"},
        {"model_name": "spoofed"},
        {"prompt_version": "spoofed"},
        {"explanation": None},
        {"explanation": ""},
        {"explanation": "  "},
        {"explanation": "x" * 2001},
        {"explanation": 1},
        {"explanation": "\x00"},
        {"explanation": "\ud800"},
        {"indicators": None},
        {"indicators": {}},
        {"indicators": [{}]},
        {"indicators": [dict(VALID["indicators"][0], severity="ALTA")]},
        {
            "indicators": [
                dict(VALID["indicators"][0], evidence_text="invented nonexistent evidence")
            ]
        },
        {"indicators": [dict(VALID["indicators"][0], indicator_type="x" * 101)]},
        {"indicators": [dict(VALID["indicators"][0], evidence_text="x" * 4001)]},
        {"indicators": [dict(VALID["indicators"][0], explanation="not in contract")]},
        {"indicators": VALID["indicators"] * 21},
    ],
)
def test_full_contract_types_bounds_and_literal_evidence(changes):
    with pytest.raises(NormalizationFailure):
        validate_output(json.dumps(dict(VALID, **changes)), SOURCE)


def test_empty_indicators_and_literal_html_not_executed_or_rewritten():
    value = dict(VALID, indicators=[], explanation="<script>do_not_execute()</script> [[" * 4)
    result = validate_output(json.dumps(value), SOURCE)
    assert result.indicators == [] and result.explanation == value["explanation"]


def test_duplicate_unicode_key_is_rejected_and_deep_braces_inside_string_are_data():
    raw = '{"priority_level":"LOW","priority_\\u006cevel":"HIGH"}'
    with pytest.raises(NormalizationFailure) as failure:
        validate_output(raw, SOURCE)
    assert failure.value.code == "NORMALIZATION_DUPLICATE_KEYS"
    assert (
        validate_output(json.dumps(dict(VALID, explanation="[{" * 30)), SOURCE).explanation
        == "[{" * 30
    )


def seed_response(env, record, value=None, **overrides):
    """Historical receipt fixture, direct SQL in isolated schema; not cloud inference evidence."""
    raw = json.dumps(value or VALID, ensure_ascii=False)
    with Session(env[0]) as session:
        case = session.get(Analysis, record["analysis_id"])
        case.inference_status = "RESPONSE_RECEIVED"
        case.request_status = "REQUESTED"
        case.provider_response = {"content": raw}
        case.provider_name = "CONTROLLED_PROVIDER_TEST"
        case.provider_metadata = {
            "provider_mode": "CONTROLLED_PROVIDER_TEST",
            "response_id": "historical-controlled",
        }
        case.model_name = "Phi-4-mini-instruct"
        case.prompt_version = "tp1-triage-v1"
        case.provider_responded_at = datetime.now(UTC)
        for key, value in overrides.items():
            setattr(case, key, value)
        session.commit()
    return raw


def normalize(client, record, **body):
    return client.post("/api/v1/analyses/" + record["analysis_id"] + "/normalize", json=body)


def result(client, record):
    return client.get("/api/v1/analyses/" + record["analysis_id"] + "/normalized-result")


@pytest.mark.parametrize(
    "marker,level,label",
    [
        ("HU13_HIGH", "HIGH", "Alta"),
        ("HU13_MEDIUM", "MEDIUM", "Media"),
        ("HU13_LOW", "LOW", "Baja"),
        ("HU13_EMPTY", "LOW", "Baja"),
    ],
)
def test_real_http_automatic_normalization_commits_and_preserves_raw(
    env, provider, marker, level, label
):
    inference.configure(env, provider)
    with inference.authenticated(env, "VERIFIER") as client:
        record = inference.create(client, raw=SOURCE + " " + marker)
        response = inference.run(client, record)
        assert response.status_code == 200, response.text
        assert (
            response.json()["normalization_status"] == "VALID"
            and response.json()["request_status"] == "PERSISTED"
        )
        document = result(client, record).json()
        assert document["priority_level"] == level and document["priority_label"] == label
        assert document["request_status"] == "PERSISTED"
        assert (
            document["analysis_code"] == record["analysis_code"]
            and document["analysis_created_at"] == record["analysis_created_at"]
        )
        assert (
            document["schema_version"] == VERSION
            and document["prompt_version"] == inference.prompt.VERSION
        )
        assert result(client, record).headers["cache-control"] == "no-store"
        raw = client.get("/api/v1/analyses/" + record["analysis_id"] + "/technical-result").json()[
            "unvalidated_output"
        ]
        assert document["explanation"] == json.loads(raw)["explanation"]
        assert document["source_sha256"] == hashlib.sha256(raw.encode()).hexdigest()
        before = document["normalized_at"]
        assert normalize(client, record).status_code == 200
        assert result(client, record).json()["normalized_at"] == before
        assert len(provider.calls) == 1
    env[0].dispose()
    with Session(env[0]) as session:
        case = session.get(Analysis, record["analysis_id"])
        assert case.provider_response["content"] == raw and case.completed_at is not None
        assert (
            case.normalization_status == "VALID"
            and case.normalization_source_sha256 == document["source_sha256"]
        )
        assert session.scalar(
            select(func.count())
            .select_from(RiskIndicator)
            .where(RiskIndicator.analysis_id == case.id)
        ) == len(document["indicators"])


@pytest.mark.parametrize(
    "marker,code",
    [
        ("HU13_SCORE_BAD", "NORMALIZATION_SCORE_INVALID"),
        ("HU13_PRIORITY_BAD", "NORMALIZATION_PRIORITY_INVALID"),
        ("HU13_MISSING", "NORMALIZATION_EXPLANATION_INVALID"),
        ("HU13_NOT_JSON", "NORMALIZATION_JSON_INVALID"),
        ("HU13_TYPES", "NORMALIZATION_SCORE_INVALID"),
    ],
)
def test_invalid_provider_output_is_distinct_from_transport_failure(env, provider, marker, code):
    inference.configure(env, provider)
    with inference.authenticated(env, "VERIFIER") as client:
        record = inference.create(client, raw=SOURCE + " " + marker)
        response = inference.run(client, record)
        assert (
            response.status_code == 200
        )  # Transport succeeded; structured result explicitly failed.
        state = response.json()
        assert (
            state["transport_status"] == "RESPONSE_RECEIVED"
            and state["normalization_status"] == "INVALID"
        )
        assert state["normalization_error_code"] == code and state["request_status"] == "FAILED"
        assert result(client, record).status_code == 409
        raw = client.get("/api/v1/analyses/" + record["analysis_id"] + "/technical-result").json()[
            "unvalidated_output"
        ]
        assert raw
        assert (
            normalize(client, record).json()["normalization_status"] == "INVALID"
            and len(provider.calls) == 1
        )
    with Session(env[0]) as session:
        case = session.get(Analysis, record["analysis_id"])
        assert (
            case.provider_response["content"] == raw
            and case.priority_score is None
            and case.priority_level is None
        )
        assert case.explanation is None and case.normalization_error_code == code
        assert session.scalar(select(func.count()).select_from(RiskIndicator)) == 0


def test_historical_receipt_normalizes_without_any_external_call(env, provider):
    inference.configure(env, provider)
    with inference.authenticated(env, "VERIFIER") as client:
        record = inference.create(client, raw=SOURCE)
        raw = seed_response(env, record)
        assert result(client, record).status_code == 409
        assert normalize(client, record).json()["normalization_status"] == "VALID"
        assert (
            client.get("/api/v1/analyses/" + record["analysis_id"] + "/technical-result").json()[
                "unvalidated_output"
            ]
            == raw
        )
    assert not provider.calls


def test_concurrent_normalization_is_single_immutable_result_and_ordered(env):
    value = copy.deepcopy(VALID)
    value["indicators"] = [dict(value["indicators"][0], indicator_type=str(i)) for i in range(5)]
    with inference.authenticated(env, "VERIFIER") as client:
        record = inference.create(client, raw=SOURCE)
        seed_response(env, record, value)
        with ThreadPoolExecutor(max_workers=4) as pool:
            responses = list(pool.map(lambda _: normalize(client, record), range(4)))
        assert all(response.status_code == 200 for response in responses)
        document = result(client, record).json()
        assert [item["indicator_type"] for item in document["indicators"]] == [
            "0",
            "1",
            "2",
            "3",
            "4",
        ]
        assert normalize(client, record).json()["normalized_at"] == document["normalized_at"]
    with Session(env[0]) as session:
        assert session.scalar(select(func.count()).select_from(RiskIndicator)) == 5


def test_real_sql_failure_rolls_back_children_and_allows_local_retry(env, provider):
    inference.configure(env, provider)
    with env[0].begin() as connection:
        connection.execute(
            text("""CREATE FUNCTION fail_norm() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN
          IF NEW.normalization_status='VALID' THEN RAISE EXCEPTION 'controlled write failure'; END IF; RETURN NEW; END $$""")
        )
        connection.execute(
            text(
                "CREATE TRIGGER controlled_norm_failure BEFORE UPDATE ON analyses FOR EACH ROW EXECUTE FUNCTION fail_norm()"
            )
        )
    with inference.authenticated(env, "VERIFIER") as client:
        record = inference.create(client, raw=SOURCE)
        raw = seed_response(env, record)
        assert normalize(client, record).status_code == 503
        state = client.get("/api/v1/analyses/" + record["analysis_id"] + "/status").json()
        assert state["normalization_status"] == "ERROR" and state["can_normalize"]
        assert (
            state["transport_status"] == "RESPONSE_RECEIVED"
            and result(client, record).status_code == 409
        )
        with Session(env[0]) as session:
            case = session.get(Analysis, record["analysis_id"])
            assert case.provider_response["content"] == raw and case.priority_score is None
            assert session.scalar(select(func.count()).select_from(RiskIndicator)) == 0
        with env[0].begin() as connection:
            connection.execute(text("DROP TRIGGER controlled_norm_failure ON analyses"))
        assert normalize(client, record).json()["normalization_status"] == "VALID"
    assert not provider.calls


@pytest.mark.parametrize("role,expected", [(None, 401), ("ADMIN", 403), ("SUPERVISOR", 403)])
def test_normalization_requires_session_role_and_private_result(env, role, expected):
    with inference.authenticated(env, "VERIFIER") as creator:
        record = inference.create(creator, raw=SOURCE)
        seed_response(env, record)
    with (
        inference.authenticated(env, role)
        if role
        else TestClient(env[1], headers={"Origin": inference.ORIGIN})
    ) as client:
        assert (
            normalize(client, record).status_code == expected
            and result(client, record).status_code == expected
        )


def test_foreign_owner_unknown_uuid_invalid_uuid_and_client_payload(env):
    with inference.authenticated(env, "VERIFIER") as creator:
        record = inference.create(creator, raw=SOURCE)
        seed_response(env, record)
        assert normalize(creator, record, priority_score=100).status_code == 422
        assert creator.post("/api/v1/analyses/not-a-uuid/normalize", json={}).status_code == 422
        assert (
            creator.post(
                "/api/v1/analyses/" + record["analysis_id"] + "/normalize",
                json={},
                headers={"Origin": "http://evil.invalid"},
            ).status_code
            == 403
        )
    with Session(env[0]) as session:
        session.get(User, env[2]["SUPERVISOR"]["id"]).role = "VERIFIER"
        session.commit()
    with inference.authenticated(env, "SUPERVISOR") as client:
        for suffix in ("normalize", "normalized-result"):

            def call(case, suffix=suffix):
                return (
                    client.post("/api/v1/analyses/" + case + "/" + suffix, json={})
                    if suffix == "normalize"
                    else client.get("/api/v1/analyses/" + case + "/" + suffix)
                )

            a, b = call(record["analysis_id"]), call(str(uuid4()))
            assert a.status_code == b.status_code == 404 and a.json() == b.json()


@pytest.mark.parametrize("transport", [None, "RUNNING", "FAILED"])
def test_no_complete_receipt_never_changes_pending_or_failed_case(env, transport):
    with inference.authenticated(env, "VERIFIER") as client:
        record = inference.create(client, raw=SOURCE)
        if transport:
            with Session(env[0]) as session:
                case = session.get(Analysis, record["analysis_id"])
                case.inference_status = transport
                case.request_status = "FAILED" if transport == "FAILED" else "REQUESTED"
                session.commit()
        assert normalize(client, record).status_code == 409
    with Session(env[0]) as session:
        assert session.get(Analysis, record["analysis_id"]).normalization_status is None


def test_missing_trusted_metadata_does_not_fabricate_model_or_prompt(env):
    with inference.authenticated(env, "VERIFIER") as client:
        record = inference.create(client, raw=SOURCE)
        seed_response(env, record, model_name=None)
        state = normalize(client, record).json()
        assert state["normalization_error_code"] == "NORMALIZATION_METADATA_MISSING"
        assert result(client, record).status_code == 409


def test_invalid_normalization_keeps_actual_file_bytes(storage_env):
    env = storage_env
    with inference.authenticated(env, "VERIFIER") as client:
        record = inference.create(client, "prueba-texto.pdf")
        seed_response(env, record, dict(VALID, priority_score=101))
        assert normalize(client, record).json()["normalization_status"] == "INVALID"
        assert (
            client.get("/api/v1/contents/" + record["content_id"] + "/file").content
            == (inference.test_file_content.SAMPLES / "prueba-texto.pdf").read_bytes()
        )
        assert (
            client.get("/api/v1/contents/" + record["content_id"]).json()["analysis_code"]
            == record["analysis_code"]
        )


@pytest.mark.parametrize(
    "operation", ["analysis", "indicator-update", "indicator-delete", "indicator-insert"]
)
def test_valid_normalized_output_cannot_be_overwritten_in_sql(env, operation):
    with inference.authenticated(env, "VERIFIER") as client:
        record = inference.create(client, raw=SOURCE)
        seed_response(env, record)
        assert normalize(client, record).json()["normalization_status"] == "VALID"
    with Session(env[0]) as session:
        with pytest.raises(IntegrityError):
            if operation == "analysis":
                session.execute(
                    text("UPDATE analyses SET priority_score=0 WHERE id=:id"),
                    {"id": record["analysis_id"]},
                )
            elif operation == "indicator-update":
                session.execute(
                    text(
                        "UPDATE risk_indicators SET evidence_text='changed' WHERE analysis_id=:id"
                    ),
                    {"id": record["analysis_id"]},
                )
            elif operation == "indicator-delete":
                session.execute(
                    text("DELETE FROM risk_indicators WHERE analysis_id=:id"),
                    {"id": record["analysis_id"]},
                )
            else:
                session.add(
                    RiskIndicator(
                        analysis_id=record["analysis_id"],
                        indicator_type="extra",
                        severity="LOW",
                        evidence_text="literal",
                    )
                )
                session.flush()
