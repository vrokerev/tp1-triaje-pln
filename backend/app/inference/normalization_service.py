"""One atomic normalized result per Analysis; raw receipt remains untouched."""

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.contents.context import CONTEXT_LIMITS
from app.inference.normalization import (
    VERSION,
    NormalizationFailure,
    source_hash,
    validate_output,
)
from app.inference.priority import priority_presentation
from app.inference.score import score_presentation
from app.models import RiskIndicator

MESSAGES = {
    "NORMALIZATION_CONTEXT_MISMATCH": "El contexto repetido por el proveedor no coincide con el original. La recomendación no se acepta.",
    "NORMALIZATION_REVIEW_POLICY_INVALID": "La explicación no cumple la obligación de revisión humana. Se conserva el original sin aceptar la recomendación.",
    "NORMALIZATION_JSON_INVALID": "La respuesta no es un objeto JSON válido conforme al contrato. No se corrigió automáticamente.",
    "NORMALIZATION_DUPLICATE_KEYS": "La respuesta contiene claves JSON duplicadas y es ambigua.",
    "NORMALIZATION_LIMIT": "La respuesta excede los límites de tamaño o profundidad de normalización.",
    "NORMALIZATION_PRIORITY_INVALID": "La prioridad recibida es inválida o falta. Solo se admiten LOW, MEDIUM y HIGH.",
    "NORMALIZATION_SCORE_INVALID": "El score recibido es inválido o falta. Debe ser un entero de 0 a 100, sin coerciones.",
    "NORMALIZATION_INDICATORS_INVALID": "Los indicadores no cumplen la estructura o los límites requeridos.",
    "NORMALIZATION_EXPLANATION_INVALID": "La explicación falta o no cumple el formato y longitud requeridos.",
    "NORMALIZATION_CONTRACT_INVALID": "La estructura contiene campos ausentes, extra o incompatibles con el contrato.",
    "NORMALIZATION_EVIDENCE_MISMATCH": "La evidencia recibida no coincide literalmente con el texto del contenido.",
    "NORMALIZATION_METADATA_MISSING": "Falta identificación del modelo o versión del prompt asociada a la respuesta.",
    "NORMALIZATION_PERSISTENCE_ERROR": "No se pudo guardar la normalización. La respuesta original se conserva; puede volver a validar sin invocar al proveedor.",
    "NORMALIZATION_CONFLICT": "Existen indicadores previos incompatibles. Se requiere revisión técnica; no se sobrescribieron.",
}


def normalization_state(case):
    status = case.normalization_status or "NOT_STARTED"
    return dict(
        normalization_status=status,
        normalization_schema_version=case.normalization_schema_version,
        normalization_error_code=case.normalization_error_code,
        normalization_message=MESSAGES.get(case.normalization_error_code)
        if case.normalization_error_code
        else (
            "Resultado estructurado válido y persistido. Requiere revisión humana; no acredita veracidad factual."
            if priority_presentation(case)["priority_available"]
            else "La respuesta almacenada está pendiente de validación estructural."
        ),
        normalized_at=case.normalization_checked_at if status == "VALID" else None,
        normalized_result_available=priority_presentation(case)["priority_available"],
        can_normalize=case.inference_status == "RESPONSE_RECEIVED"
        and case.provider_response is not None
        and (
            status in ("NOT_STARTED", "ERROR")
            or (status == "INVALID" and case.normalization_schema_version != VERSION)
        ),
    )


def normalize(engine, analysis_id, user_id):
    from app.inference.service import owned

    try:
        with Session(engine) as session:
            case, content = owned(session, analysis_id, user_id, lock=True)
            if case.normalization_status == "VALID":
                return
            if case.inference_status != "RESPONSE_RECEIVED" or not case.provider_response:
                raise HTTPException(
                    409, "El caso no dispone de una respuesta completa de transporte para validar."
                )
            case.request_status = "NORMALIZING"
            session.flush()
            raw = case.provider_response.get("content")
            digest = source_hash(raw) if isinstance(raw, str) else None
            if (
                case.normalization_status == "INVALID"
                and case.normalization_schema_version == VERSION
                and case.normalization_source_sha256 == digest
            ):
                return
            checked_at = session.scalar(select(func.clock_timestamp()))
            try:
                data = validate_output(
                    raw,
                    (
                        content.extracted_text
                        if content.content_type in ("FILE", "IMAGE")
                        else content.raw_text
                    )
                    or "",
            require_human_review=case.prompt_version
                    in {"tp1-triage-v4", "tp1-triage-v5", "tp1-triage-v6", "tp1-triage-v7", "tp1-triage-v8"},
                    expected_context={field: getattr(content, field) for field in CONTEXT_LIMITS},
                )
                if (
                    not case.model_name
                    or not case.model_name.strip()
                    or not case.prompt_version
                    or not case.prompt_version.strip()
                ):
                    raise NormalizationFailure("NORMALIZATION_METADATA_MISSING")
                if session.scalar(
                    select(func.count())
                    .select_from(RiskIndicator)
                    .where(RiskIndicator.analysis_id == case.id)
                ):
                    raise NormalizationFailure("NORMALIZATION_CONFLICT")
            except NormalizationFailure as failure:
                case.normalization_status = "INVALID"
                case.normalization_error_code = failure.code
                case.request_status = "FAILED"
            else:
                # Insert children before marking parent VALID; the immutable-result trigger then seals both.
                session.add_all(
                    [
                        RiskIndicator(
                            analysis_id=case.id,
                            normalization_position=position,
                            **item.model_dump(),
                        )
                        for position, item in enumerate(data.indicators)
                    ]
                )
                case.priority_level = data.priority_level
                case.priority_score = data.priority_score
                case.explanation = data.explanation
                case.request_status = "VALIDATED"
                session.flush()
                case.normalization_status = "VALID"
                case.normalization_error_code = None
                case.request_status = "PERSISTED"
                case.completed_at = checked_at
            case.normalization_schema_version = VERSION
            case.normalization_source_sha256 = digest
            case.normalization_checked_at = checked_at
            session.commit()  # No caller sees PERSISTED until this succeeds.
    except SQLAlchemyError:
        try:
            with Session(engine) as session:
                case, _ = owned(session, analysis_id, user_id, lock=True)
                if case.normalization_status != "VALID":
                    case.normalization_status = "ERROR"
                    case.normalization_error_code = "NORMALIZATION_PERSISTENCE_ERROR"
                    case.normalization_schema_version = VERSION
                    case.request_status = "FAILED"
                    session.commit()
        except SQLAlchemyError:
            pass
        raise HTTPException(503, MESSAGES["NORMALIZATION_PERSISTENCE_ERROR"]) from None


def get_result(engine, analysis_id, user_id):
    from app.inference.service import owned

    with Session(engine) as session:
        case, content = owned(session, analysis_id, user_id)
        presentation = priority_presentation(case)
        score = score_presentation(case)
        if not presentation["priority_available"] or not score["score_available"]:
            raise HTTPException(409, "No hay un resultado estructurado válido para este caso.")
        indicators = session.scalars(
            select(RiskIndicator)
            .where(RiskIndicator.analysis_id == case.id)
            .order_by(
                RiskIndicator.normalization_position, RiskIndicator.created_at, RiskIndicator.id
            )
        ).all()
        return dict(
            requires_human_review=True,
            analysis_id=case.id,
            content_id=content.id,
            analysis_code=case.formal_code,
            analysis_created_at=case.created_at,
            normalization_status="VALID",
            request_status=case.request_status,
            schema_version=case.normalization_schema_version,
            normalized_at=case.normalization_checked_at,
            source_sha256=case.normalization_source_sha256,
            provider_mode=case.provider_name or "UNKNOWN",
            **presentation,
            **score,
            explanation=case.explanation,
            indicators=[
                dict(
                    indicator_type=item.indicator_type,
                    severity=item.severity,
                    evidence_text=item.evidence_text,
                )
                for item in indicators
            ],
            model_name=case.model_name,
            prompt_version=case.prompt_version,
        )
