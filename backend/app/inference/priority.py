"""Read-only HU-14 projection of HU-13's persisted result; no classification."""

from typing import Literal

from pydantic import BaseModel

from app.inference.normalization import LABELS, Level


class PriorityPresentation(BaseModel):
    priority_available: bool
    priority_level: Level | None
    priority_label: Literal["Alta", "Media", "Baja"] | None
    priority_message: str
    priority_provider_mode: str | None


def priority_presentation(case):
    available = (
        case.normalization_status == "VALID"
        and case.request_status == "PERSISTED"
        and case.priority_level in LABELS
    )
    if available:
        message = "Prioridad recomendada para revisión humana. No representa una verificación de veracidad."
    elif case.normalization_status in ("INVALID", "ERROR"):
        message = "Prioridad no disponible. La respuesta no tiene una normalización válida; el caso se conserva."
    elif case.request_status == "FAILED" or case.inference_status in ("FAILED", "INTERRUPTED"):
        message = "Prioridad no disponible. El procesamiento no produjo un resultado válido; el caso se conserva."
    elif case.request_status == "PENDING" and not case.inference_status:
        message = "Prioridad aún no disponible. Análisis pendiente."
    else:
        message = "Prioridad aún no disponible. Todavía no existe un resultado estructurado válido y persistido."
    return dict(
        priority_available=available,
        priority_level=case.priority_level if available else None,
        priority_label=LABELS[case.priority_level] if available else None,
        priority_message=message,
        priority_provider_mode=case.provider_name,
    )
