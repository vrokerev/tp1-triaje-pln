import { Link } from 'react-router-dom'
import type { ReactNode } from 'react'

export const pendingViews = {
  bandeja: { title: 'Bandeja de análisis', detail: 'Consulta, búsqueda y priorización de los análisis registrados.', section: 'Análisis de la organización', columns: ['Código', 'Prioridad', 'Contenido', 'Asignado', 'Estado'] },
  procesamiento: { title: 'Procesamiento', detail: 'Seguimiento de una solicitud de análisis y sus estados reales.', section: 'Estado de la solicitud', columns: [] },
  resultado: { title: 'Resultado del análisis', detail: 'Recomendación de prioridad, indicadores y revisión humana.', section: 'Recomendación y evidencia', columns: [] },
  historial: { title: 'Historial', detail: 'Versiones y trazabilidad de cada análisis y sus revisiones.', section: 'Historial de cambios del análisis', columns: ['Fecha', 'Actor', 'Evento', 'Detalle'] },
  supervision: { title: 'Supervisión', detail: 'Asignación de casos y seguimiento del trabajo del equipo.', section: 'Equipo y asignaciones', columns: ['Análisis', 'Prioridad', 'Verificador', 'Estado', 'Acción'] },
} as const
export type PendingViewKey = keyof typeof pendingViews

export default function PendingView({ view, secondaryHeading = false, children }: { view: PendingViewKey; secondaryHeading?: boolean; children?: ReactNode }) {
  const info = pendingViews[view]
  if (view === 'procesamiento' || view === 'resultado') {
    return <section className="future-view" aria-label={info.title}>
      <div className="page-intro">{secondaryHeading ? <h2>{info.title}</h2> : <h1>{info.title}</h1>}<p>{info.detail}</p></div>
      <section className="surface"><h2>Selecciona un análisis</h2>
        <p>Abre un caso desde la Bandeja para consultar su procesamiento o resultado. Todavía no has seleccionado un caso en esta pantalla.</p>
        <div className="record-actions"><Link className="text-link" to="/bandeja">Elegir un análisis en la Bandeja</Link><Link className="text-link" to="/nuevo-analisis">Registrar nuevo contenido</Link></div>
        <p className="helper-text">Consultar un caso existente no realiza otra llamada a Foundry. Todos los resultados requieren revisión humana.</p>
      </section>
    </section>
  }
  return <section className="future-view" aria-label={info.title}>
    <div className="page-intro"><p className="access-caption">ESPACIO DE TRABAJO</p>{secondaryHeading ? <h2>{info.title}</h2> : <h1>{info.title}</h1>}<p>{info.detail}</p></div>
    {children}
    <div className="pending-banner" role="note"><span className="pending-badge">Pendiente</span><div><strong>Funcionalidad pendiente de implementación</strong><p>{view === 'bandeja' ? 'Listado general, filtros y asignaciones pendientes. El Verificador dispone de consulta individual por código.' : 'Esta vista prepara la presentación y navegación. Las operaciones se incorporarán en sus historias de usuario; no hay solicitudes ni resultados de análisis disponibles aquí.'}</p></div></div>
    <section className="surface"><h2>{info.section}</h2>
      {info.columns.length > 0 ? <><p className="helper-text">Estructura prevista de columnas. La consulta de registros y acciones aún no está implementada.</p>
          <div className="admin-table-scroll" tabIndex={0} role="region" aria-label={`Estructura prevista de ${info.title}, desplazamiento horizontal`}><table className="admin-table"><caption className="sr-only">Presentación futura, sin registros consultados</caption><thead><tr>{info.columns.map(column => <th scope="col" key={column}>{column}</th>)}</tr></thead><tbody><tr><td colSpan={info.columns.length}>Consulta pendiente de implementación. No se han cargado registros.</td></tr></tbody></table></div></> :
          <div className="empty-state"><span aria-hidden="true" className="empty-mark">—</span><h3>No hay registros disponibles en esta vista</h3><p>Esta consulta está pendiente de implementación.</p></div>}
    </section><Link className="text-link" to="/inicio">Volver a Inicio</Link>
  </section>
}
