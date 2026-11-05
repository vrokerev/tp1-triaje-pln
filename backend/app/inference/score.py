"""HU-15 read-only presentation of the existing normalized Analysis score."""

from typing import Annotated

from pydantic import BaseModel, Field

from app.inference.priority import priority_presentation

ScoreValue = Annotated[int, Field(strict=True, ge=0, le=100)]


class ScorePresentation(BaseModel):
    score_available: bool
    priority_score: ScoreValue | None
    score_message: str


def score_presentation(case):
    score = case.priority_score
    available = (
        priority_presentation(case)["priority_available"]
        and type(score) is int
        and 0 <= score <= 100
    )
    return dict(
        score_available=available,
        priority_score=score if available else None,
        score_message=(
            "Este puntaje ayuda a ordenar la atención de revisión periodística. "
            "No representa una probabilidad o porcentaje de falsedad ni certeza factual. "
            "Requiere revisión humana."
            if available
            else "Puntaje validado aún no disponible. La ausencia de puntaje no equivale a cero."
        ),
    )
