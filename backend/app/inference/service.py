"""Short DB claim, external call without a transaction, then technical receipt."""

from datetime import UTC, datetime, timedelta

from fastapi import HTTPException
from sqlalchemy import func, select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.inference import prompt
from app.inference.normalization_service import normalization_state, normalize
from app.inference.priority import priority_presentation
from app.inference.provider import ProviderFailure
from app.inference.score import score_presentation
from app.models import Analysis, Content

MESSAGES = {
    "REAL_CALL_LIMIT": "Se agotó el máximo autorizado de invocaciones reales. Se requiere una nueva autorización; no se envió otra solicitud.",
    "REAL_BUDGET_UNAVAILABLE": "No se pudo comprobar el límite persistente de consumo. No se envió la solicitud.",
    "NOT_CONFIGURED": "La integración requiere endpoint, deployment, credencial, límites y autorización de consumo válidos.",
    "PROVIDER_AUTH": "El servicio de PLN rechazó la autenticación del backend. Contacte al responsable de configuración.",
    "PROVIDER_RATE_LIMIT": "El proveedor limitó las solicitudes. El caso se conserva; no se reenvía automáticamente.",
    "PROVIDER_UNAVAILABLE": "El proveedor de PLN no está disponible. El caso y el archivo se conservan.",
    "PROVIDER_REJECTED": "El proveedor rechazó la solicitud. No se generó un resultado validado.",
    "PROVIDER_CONTENT_FILTER": "Azure bloqueó la solicitud por su política de contenido. El caso requiere revisión manual; no se asignó prioridad ni puntaje automáticos.",
    "PROVIDER_TIMEOUT": "Se agotó el tiempo de espera del proveedor. El caso se conserva; la ejecución externa puede ser incierta.",
    "PROVIDER_NETWORK": "Falló la comunicación con el proveedor. El caso se conserva; no se reenvía automáticamente.",
    "INVALID_RESPONSE": "El proveedor devolvió una respuesta técnica vacía o inesperada. No hay resultado validado.",
    "INCOMPLETE_RESPONSE": "La respuesta del proveedor quedó incompleta o bloqueada. No hay resultado validado.",
    "PERSISTENCE_ERROR": "No se pudo guardar la respuesta técnica. El caso se conserva; no se repetirá la llamada automáticamente.",
    "INTERNAL_PROVIDER_ERROR": "La integración no pudo completar la operación. El caso se conserva.",
    "INTERRUPTED": "La ejecución no tiene confirmación persistida dentro del plazo. No se reenviará automáticamente.",
}

RECOVERABLE_ERRORS = frozenset({
    "PROVIDER_TIMEOUT", "PROVIDER_NETWORK", "PROVIDER_UNAVAILABLE",
    "PROVIDER_RATE_LIMIT", "PERSISTENCE_ERROR", "INTERRUPTED",
})


def owned(session, analysis_id, user_id, *, lock=False):
    query = (
        select(Analysis, Content)
        .join(Content, Content.id == Analysis.content_id)
        .where(
            Analysis.id == analysis_id,
            Analysis.requested_by == user_id,
            Content.created_by == user_id,
        )
    )
    row = session.execute(query.with_for_update(of=Analysis) if lock else query).first()
    if not row:
        raise HTTPException(404, "Análisis no disponible")
    return row


def snapshot(case, provider):
    status = case.inference_status or "NOT_STARTED"
    code = case.last_error_code
    if status == "RUNNING" and case.execution_deadline < datetime.now(UTC):
        status, code = "INTERRUPTED", "INTERRUPTED"
    if status == "NOT_STARTED" and provider.budget_error():
        code = provider.budget_error()
    if status == "NOT_STARTED" and not provider.ready:
        code = "NOT_CONFIGURED"
    return dict(
        requires_human_review=True,
        application_status=(
            "ANALYZED"
            if priority_presentation(case)["priority_available"]
            else "MANUAL_REVIEW_REQUIRED"
            if status in ("FAILED", "INTERRUPTED")
            or case.normalization_status in ("INVALID", "ERROR")
            else "PROCESSING"
            if status == "RUNNING"
            else "PENDING"
        ),
        **priority_presentation(case),
        **score_presentation(case),
        content_id=case.content_id,
        analysis_id=str(case.id),
        analysis_code=case.formal_code,
        analysis_created_at=case.created_at,
        request_status=case.request_status,
        transport_status=status,
        integration_ready=provider.ready,
        provider_mode=provider.mode,
        can_run=status == "NOT_STARTED"
        and provider.ready
        and provider.budget_error() is None
        and case.attempt_count == 0
        and case.request_status in ("RECEIVED", "PENDING"),
        can_retry=(
            case.last_error_code in RECOVERABLE_ERRORS
            and case.request_status in ("FAILED", "PENDING")
            and case.normalization_status != "VALID"
            and case.provider_response is None
        ),
        model_name=case.model_name,
        prompt_version=case.prompt_version,
        started_at=case.started_at,
        response_received_at=case.provider_responded_at,
        error_code=code,
        message=MESSAGES.get(code)
        if code
        else (
            "Respuesta técnica recibida. Su estado de validación estructural se informa por separado."
            if status == "RESPONSE_RECEIVED"
            else "Solicitud iniciada al proveedor."
            if status == "RUNNING"
            else "Caso pendiente de solicitud de PLN."
        ),
        metadata=case.provider_metadata,
        result_available=case.provider_response is not None,
        **normalization_state(case),
    )


def get_status(engine, provider, analysis_id, user_id, *, result=False):
    with Session(engine) as session:
        case, _ = owned(session, analysis_id, user_id)
        data = snapshot(case, provider)
        if result:
            if case.provider_response is None:
                raise HTTPException(409, "No hay una respuesta técnica disponible.")
            data["unvalidated_output"] = case.provider_response["content"]
            data["normalized"] = False
        return data


def claim(engine, provider, analysis_id, user_id, *, allow_retry=False):
    s = provider.settings
    with Session(engine) as session:
        # Database-wide admission lock held only for claim, never during HTTP.
        session.execute(text("SELECT pg_advisory_xact_lock(121200001)"))
        case, content = owned(session, analysis_id, user_id, lock=True)
        if case.inference_status == "RUNNING":
            return None
        if case.attempt_count and not allow_retry:
            return None
        if case.request_status not in ("PENDING", "RECEIVED", "NORMALIZING"):
            raise HTTPException(409, "El caso no está pendiente de una primera solicitud de PLN.")
        if case.attempt_count and case.last_error_code not in RECOVERABLE_ERRORS:
            raise HTTPException(409, "El caso no admite otro procesamiento.")
        budget_code = provider.budget_error()
        if budget_code:
            raise HTTPException(429, MESSAGES[budget_code])
        if not provider.ready:
            raise HTTPException(503, MESSAGES["NOT_CONFIGURED"])
        messages, input_hash = prompt.prepare(content, s)
        now = session.scalar(select(func.clock_timestamp()))
        active = session.scalar(
            select(func.count())
            .select_from(Analysis)
            .where(Analysis.inference_status == "RUNNING", Analysis.execution_deadline > now)
        )
        daily = session.scalar(
            select(func.count())
            .select_from(Analysis)
            .where(Analysis.started_at >= now.replace(hour=0, minute=0, second=0, microsecond=0))
        )
        if active >= s.foundry_max_concurrent or daily >= s.foundry_daily_request_limit:
            raise HTTPException(
                429, "Se alcanzó el límite local de concurrencia o solicitudes diarias de PLN."
            )
        case.inference_status = "RUNNING"
        case.request_status = "NORMALIZING"
        case.started_at = now
        case.execution_deadline = now + timedelta(seconds=s.foundry_timeout_seconds + 15)
        case.attempt_count += 1
        case.provider_name = provider.mode
        case.deployment_name = s.foundry_deployment
        case.prompt_sha256 = prompt.SHA256
        case.prompt_version = prompt.VERSION
        case.input_sha256 = input_hash
        case.last_error_code = None
        session.flush()
        case.request_status = "REQUESTED"
        session.commit()
        return messages


def finish(engine, analysis_id, reply, error, provider, failure_metadata=None):
    with Session(engine) as session:
        case = session.get(Analysis, analysis_id, with_for_update=True)
        case.inference_status = "FAILED" if error else "RESPONSE_RECEIVED"
        case.request_status = "PENDING" if error in RECOVERABLE_ERRORS else "FAILED" if error else "REQUESTED"
        case.last_error_code = error
        if failure_metadata:
            case.provider_metadata = failure_metadata
            if isinstance(failure_metadata.get("http_status"), int):
                case.provider_responded_at = session.scalar(select(func.clock_timestamp()))
        if reply:
            case.provider_response = {"content": reply.output}
            case.provider_metadata = reply.metadata
            case.provider_responded_at = session.scalar(select(func.clock_timestamp()))
            case.model_name = provider.settings.foundry_model
            case.prompt_version = prompt.VERSION
        # completed_at belongs to the full normalized analysis, still unavailable.
        session.commit()


def retry(engine, provider, analysis_id, user_id):
    with Session(engine) as session:
        case, _ = owned(session, analysis_id, user_id, lock=True)
        if case.normalization_status == "VALID" or case.provider_response is not None:
            raise HTTPException(409, "El caso ya tiene un resultado técnico; no se puede reintentar.")
        if case.request_status not in ("FAILED", "PENDING") or case.last_error_code not in RECOVERABLE_ERRORS:
            if case.inference_status == "RUNNING":
                raise HTTPException(409, "El caso ya tiene un procesamiento en curso.")
            raise HTTPException(409, "El caso no tiene un error recuperable para reintentar.")
        case.inference_status = None
        case.request_status = "PENDING"
        session.commit()
    return run(engine, provider, analysis_id, user_id, allow_retry=True)


async def run(engine, provider, analysis_id, user_id, *, allow_retry=False):
    messages = claim(engine, provider, analysis_id, user_id, allow_retry=allow_retry)
    if messages is None:
        return get_status(engine, provider, analysis_id, user_id), 200
    reply, error, failure_metadata = None, None, None
    try:
        reply = await provider.infer(messages)
        error = reply.error
    except ProviderFailure as failure:
        error = failure.code
        failure_metadata = failure.metadata
    except Exception:
        error = "INTERNAL_PROVIDER_ERROR"
    try:
        finish(engine, analysis_id, reply, error, provider, failure_metadata)
    except SQLAlchemyError:
        # Never retry network. A fresh short transaction marks an unconfirmed save safely.
        try:
            with Session(engine) as session:
                case = session.get(Analysis, analysis_id, with_for_update=True)
                if case.inference_status == "RUNNING":
                    case.inference_status = "FAILED"
                    case.request_status = "FAILED"
                    case.last_error_code = "PERSISTENCE_ERROR"
                    session.commit()
        except SQLAlchemyError:
            pass  # Lease expiry communicates uncertainty if the database is still unavailable.
        raise HTTPException(503, MESSAGES["PERSISTENCE_ERROR"]) from None
    code = (
        504
        if error == "PROVIDER_TIMEOUT"
        else 429
        if error == "PROVIDER_RATE_LIMIT"
        else 502
        if error
        else 200
    )
    if not error:
        normalize(engine, analysis_id, user_id)
    return get_status(engine, provider, analysis_id, user_id), code
