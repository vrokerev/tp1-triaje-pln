export interface IdentityValues { analysis_code?: string; analysis_created_at?: string; analysis_status: string }

export function formatAnalysisTime(value: string) {
  return new Intl.DateTimeFormat('es-PE', { dateStyle: 'medium', timeStyle: 'medium', timeZone: 'America/Lima', hour12: false }).format(new Date(value))
}

export default function AnalysisIdentity({ record, showStatus = true }: { record: IdentityValues; showStatus?: boolean }) {
  return <section className="analysis-identity" aria-label="Identificación del análisis">
    <p className="helper-text">Código del análisis</p>
    <h2 className="analysis-code" data-testid="analysis-code">{record.analysis_code ?? 'Identificación no disponible'}</h2>
    <dl className="record-metadata"><div><dt>Fecha y hora de creación del análisis</dt><dd>{record.analysis_created_at ? <><time data-testid="analysis-created-at" dateTime={record.analysis_created_at}>{formatAnalysisTime(record.analysis_created_at)}</time> (hora de Perú)</> : 'Fecha no disponible'}</dd></div>
      {showStatus && <div><dt>Estado del caso</dt><dd>{record.analysis_status}</dd></div>}
    </dl>
  </section>
}
