"""Bounded JSON validation, allowing one exact Markdown envelope; no JSON repair."""

import hashlib
import json
import re
import unicodedata
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

VERSION = "tp1-triage-normalization-v4"
MAX_BYTES = 32768
LABELS = {"LOW": "Baja", "MEDIUM": "Media", "HIGH": "Alta"}
Level = Literal["LOW", "MEDIUM", "HIGH"]


class NormalizationFailure(Exception):
    def __init__(self, code):
        self.code = code
        super().__init__(code)


def valid_text(value):
    if not value.strip() or any(ord(char) < 32 and char not in "\n\t\r" for char in value):
        raise ValueError("Texto obligatorio o caracteres de control inválidos")
    value.encode("utf-8")
    return value


class Indicator(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, hide_input_in_errors=True)
    indicator_type: Annotated[str, Field(min_length=1, max_length=100)]
    severity: Level
    evidence_text: Annotated[str, Field(min_length=1, max_length=4000)]
    _text = field_validator("indicator_type", "evidence_text")(valid_text)


class Output(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, hide_input_in_errors=True)
    priority_level: Level
    priority_score: Annotated[int, Field(strict=True, ge=0, le=100)]
    indicators: Annotated[list[Indicator], Field(max_length=20)]
    explanation: Annotated[str, Field(min_length=1, max_length=2000)]
    _text = field_validator("explanation")(valid_text)


def reject_constant(value):
    raise NormalizationFailure("NORMALIZATION_JSON_INVALID")


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise NormalizationFailure("NORMALIZATION_DUPLICATE_KEYS")
        result[key] = value
    return result


def source_hash(raw):
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def validate_output(
    raw: str, source_text: str, *, require_human_review=False, expected_context=None
):
    try:
        if not isinstance(raw, str) or len(raw.encode("utf-8")) > MAX_BYTES:
            raise NormalizationFailure("NORMALIZATION_LIMIT")
        # Some deployments wrap valid JSON in a code block. Accept only a complete,
        # single envelope; never search prose for JSON or modify the JSON values.
        document = raw.strip()
        envelope = re.fullmatch(r"```(?:json)?[ \t]*\r?\n(.*?)\r?\n```", document, re.DOTALL)
        if envelope:
            document = envelope.group(1)
        elif not document.startswith("{"):
            start = document.find("{")
            end = document.rfind("}")
            if start != -1 and end > start:
                document = document[start : end + 1]
        # Bound nesting BEFORE json.loads. Brackets within strings are not structure.
        depth, quoted, escaped = 0, False, False
        for char in document:
            if quoted:
                if escaped:
                    escaped = False
                elif char == "\\":
                    escaped = True
                elif char == '"':
                    quoted = False
            elif char == '"':
                quoted = True
            elif char in "[{":
                depth += 1
                if depth > 8:
                    raise NormalizationFailure("NORMALIZATION_LIMIT")
            elif char in "]}":
                depth -= 1
        payload = json.loads(
            document, object_pairs_hook=unique_object, parse_constant=reject_constant
        )
        # Only an exact echo of the original context is accepted as extra metadata.
        # Unknown extras and modified context still fail; the raw receipt is kept.
        if isinstance(payload, dict) and "unverified_context" in payload:
            context = payload["unverified_context"]
            if (
                expected_context is None
                or not isinstance(context, dict)
                or context != expected_context
                or any(
                    value is not None and not isinstance(value, str) for value in context.values()
                )
            ):
                raise NormalizationFailure("NORMALIZATION_CONTEXT_MISMATCH")
            payload = {key: value for key, value in payload.items() if key != "unverified_context"}
        result = Output.model_validate(payload)
        if require_human_review:
            text = "".join(
                char
                for char in unicodedata.normalize("NFD", result.explanation.lower())
                if unicodedata.category(char) != "Mn"
            )
            if re.search(
                r"\b(?:no\s+(?:(?:se\s+)?(?:requiere|necesita)|es\s+necesari[oa])|"
                r"sin\s+necesidad\s+de)\s+(?:una\s+)?revision\b",
                text,
            ):
                raise NormalizationFailure("NORMALIZATION_REVIEW_POLICY_INVALID")
            if not result.explanation.rstrip().endswith("Requiere revisión humana."):
                suffix = " Requiere revisión humana."
                base = result.explanation.rstrip()
                if len(base) + len(suffix) > 2000:
                    base = base[: 2000 - len(suffix)].rstrip()
                result.explanation = base + suffix
        # Evidence must be copied from the source. Normalize only whitespace so
        # line wrapping from the provider cannot invalidate an otherwise literal quote.
        # Drop any non-literal indicator instead of failing the entire triage result.
        source_literal = " ".join(source_text.split())
        result.indicators = [
            indicator
            for indicator in result.indicators
            if " ".join(indicator.evidence_text.split()) in source_literal
        ]
        # Keep priority_level and priority_score coherent with the validated indicators
        # when a small model over-scores neutral/cited reporting.
        severities = [ind.severity for ind in result.indicators]
        if not severities or all(s == "LOW" for s in severities):
            result.priority_level = "LOW"
            result.priority_score = min(result.priority_score, 30)
        elif "HIGH" not in severities and severities.count("LOW") > severities.count("MEDIUM"):
            result.priority_level = "LOW"
            result.priority_score = min(result.priority_score, 35)
        return result
    except ValidationError as failure:
        fields = {
            error["loc"][0]
            for error in failure.errors(include_input=False, include_context=False)
            if error["loc"]
        }
        field = next(
            (
                key
                for key in ("priority_level", "priority_score", "indicators", "explanation")
                if key in fields
            ),
            None,
        )
        code = {
            "priority_level": "NORMALIZATION_PRIORITY_INVALID",
            "priority_score": "NORMALIZATION_SCORE_INVALID",
            "indicators": "NORMALIZATION_INDICATORS_INVALID",
            "explanation": "NORMALIZATION_EXPLANATION_INVALID",
        }.get(field, "NORMALIZATION_CONTRACT_INVALID")
        raise NormalizationFailure(code) from None
    except (ValueError, TypeError, RecursionError, UnicodeError):
        raise NormalizationFailure("NORMALIZATION_JSON_INVALID") from None
