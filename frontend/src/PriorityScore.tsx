import { useId } from 'react'

export interface ScorePresentation {
  score_available: boolean
  priority_score: number | null
  score_message: string
}

export default function PriorityScore({ value }: { value: Partial<ScorePresentation> }) {
  const heading = useId()
  const score = value.priority_score
  const available = value.score_available === true && typeof score === 'number' && Number.isInteger(score) && score >= 0 && score <= 100
  return <section className="score-card" aria-labelledby={heading}>
    <h2 id={heading}>Puntaje de priorización</h2>
    {available
      ? <><p className="score-value"><output aria-labelledby={heading} data-testid="priority-score">{score} de 100</output></p><p className="helper-text">Escala de 0 a 100 · Recomendación para revisión humana</p></>
      : <p className="score-unavailable" role="status">Sin puntaje validado disponible</p>}
    <p>{value.score_message || 'Puntaje validado aún no disponible. La ausencia de puntaje no equivale a cero.'}</p>
  </section>
}
