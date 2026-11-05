import { useId } from 'react'

export interface PriorityPresentation {
  priority_available: boolean
  priority_level: 'LOW' | 'MEDIUM' | 'HIGH' | null
  priority_label: 'Baja' | 'Media' | 'Alta' | null
  priority_message: string
  priority_provider_mode: string | null
}

export default function PriorityCard({ value }: { value: Partial<PriorityPresentation> }) {
  const heading = useId()
  return <section className="priority-card" aria-labelledby={heading}>
    <h2 id={heading}>Prioridad recomendada</h2>
    {value.priority_available && value.priority_level && value.priority_label
      ? <p><strong className="priority-badge" data-testid="recommended-priority" data-level={value.priority_level}>{value.priority_label}</strong></p>
      : <p className="priority-unavailable" role="status">Sin prioridad disponible</p>}
    <p>{value.priority_message || 'Todavía no existe una prioridad válida disponible para consultar.'}</p>
    <p className="helper-text">La decisión editorial requiere revisión periodística humana.</p>
    {value.priority_provider_mode === 'CONTROLLED_PROVIDER_TEST' && <p className="pending-banner"><strong>PROVEEDOR DE PRUEBA CONTROLADO · SIN INFERENCIA REAL DE FOUNDRY</strong></p>}
  </section>
}
