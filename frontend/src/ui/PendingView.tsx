import { Link } from 'react-router-dom'

export const pendingViews = {
  bandeja: { title: 'Bandeja de análisis', detail: 'Consulta, búsqueda y priorización de los análisis registrados.', section: 'Análisis de la organización', columns: ['Código', 'Prioridad', 'Contenido', 'Asignado', 'Estado'] },
  'nuevo-analisis': { title: 'Nuevo análisis', detail: 'Registro de texto, enlaces y archivos con contexto adicional.', section: 'Contenido a analizar', columns: [] },
  procesamiento: { title: 'Procesamiento', detail: 'Seguimiento de una solicitud de análisis y sus estados reales.', section: 'Estado de la solicitud', columns: [] },
  resultado: { title: 'Resultado del análisis', detail: 'Recomendación de prioridad, indicadores y revisión humana.', section: 'Recomendación y evidencia', columns: [] },
  historial: { title: 'Historial', detail: 'Versiones y trazabilidad de cada análisis y sus revisiones.', section: 'Historial de cambios del análisis', columns: ['Fecha', 'Actor', 'Evento', 'Detalle'] },
  supervision: { title: 'Supervisión', detail: 'Asignación de casos y seguimiento del trabajo del equipo.', section: 'Equipo y asignaciones', columns: ['Análisis', 'Prioridad', 'Verificador', 'Estado', 'Acción'] },
} as const
export type PendingViewKey = keyof typeof pendingViews

export default function PendingView({ view, secondaryHeading = false }: { view: PendingViewKey; secondaryHeading?: boolean }) {
  const info = pendingViews[view]
  return <section className="future-view" aria-label={info.title}>
    <div className="page-intro"><p className="access-caption">ESPACIO DE TRABAJO</p>{secondaryHeading ? <h2>{info.title}</h2> : <h1>{info.title}</h1>}<p>{info.detail}</p></div>
    <div className="pending-banner" role="note"><span className="pending-badge">Pendiente</span><div><strong>Funcionalidad pendiente de implementación</strong><p>Esta vista prepara la presentación y navegación. Las operaciones se incorporarán en sus historias de usuario; no hay solicitudes ni resultados de análisis disponibles aquí.</p></div></div>
    <section className="surface"><h2>{info.section}</h2>
      {view === 'nuevo-analisis' ? <><fieldset disabled aria-describedby="new-analysis-pending"><legend>Tipo de contenido</legend>
        <label>Formato previsto<select><option>Texto</option><option>Enlace</option><option>Archivo / imagen</option></select></label>
        <label htmlFor="future-content">Contenido a analizar</label><textarea id="future-content" rows={6} placeholder="Disponible al implementar el registro de contenido" />
        <div className="form-grid"><label>Origen, autor o canal<input placeholder="Contexto del contenido" /></label><label>Motivo de revisión<input placeholder="Contexto adicional" /></label></div>
        <button type="button">Solicitar análisis (pendiente)</button></fieldset><p id="new-analysis-pending" className="helper-text">El formulario permanece deshabilitado hasta implementar las historias de registro y solicitud. No envía ni guarda contenido.</p></> :
        info.columns.length > 0 ? <><p className="helper-text">Estructura prevista de columnas. La consulta de registros y acciones aún no está implementada.</p>
          <div className="admin-table-scroll" tabIndex={0} role="region" aria-label={`Estructura prevista de ${info.title}, desplazamiento horizontal`}><table className="admin-table"><caption className="sr-only">Presentación futura, sin registros consultados</caption><thead><tr>{info.columns.map(column => <th scope="col" key={column}>{column}</th>)}</tr></thead><tbody><tr><td colSpan={info.columns.length}>Consulta pendiente de implementación. No se han cargado registros.</td></tr></tbody></table></div></> :
          <div className="empty-state"><span aria-hidden="true" className="empty-mark">—</span><h3>{view === 'procesamiento' ? 'No hay una solicitud en procesamiento' : 'No hay un resultado de análisis disponible'}</h3><p>{view === 'procesamiento' ? 'Cuando se implemente el flujo, aquí se mostrará el estado confirmado por el servidor.' : 'No se presenta score, prioridad ni evidencia generada hasta integrar y validar el servicio de análisis.'}</p></div>}
    </section><Link className="text-link" to="/inicio">Volver a Inicio</Link>
  </section>
}
