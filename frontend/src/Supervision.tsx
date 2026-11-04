import { useEffect, useRef, useState } from 'react'
import { ApiError, authRequest } from './auth-api'
import Confirmation from './ui/Confirmation'

interface Person { id: string; email: string; is_active: boolean; is_demo: boolean }
interface Verifier extends Person { supervisor_id: string | null; supervisor_email: string | null }
interface Data { verifiers: Verifier[]; supervisors: Person[] }
interface Props { revision: number; onPermissionChange: () => Promise<void>; onSaved: () => Promise<void> }

export default function Supervision({ revision, onPermissionChange, onSaved }: Props) {
  const [data, setData] = useState<Data>({ verifiers: [], supervisors: [] })
  const [drafts, setDrafts] = useState<Record<string, string>>({})
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [notice, setNotice] = useState<{ text: string; error: boolean } | null>(null)
  const [confirmation, setConfirmation] = useState<{ verifier: Verifier; supervisor: Person } | null>(null)
  const inFlight = useRef(false)

  async function handleError(error: unknown) {
    setNotice({ text: error instanceof ApiError ? error.message : 'No se pudo conectar con el servidor.', error: true })
    if (error instanceof ApiError && [401, 403].includes(error.status)) {
      setData({ verifiers: [], supervisors: [] })
      await onPermissionChange()
    }
  }
  async function load(signal?: AbortSignal) {
    setLoading(true)
    try {
      const next = await authRequest<Data>('/users/supervision', { signal })
      if (signal?.aborted) return
      setData(next)
      setDrafts({})
    } catch (error) { if (!signal?.aborted) await handleError(error) }
    finally { if (!signal?.aborted) setLoading(false) }
  }
  useEffect(() => { const controller = new AbortController(); void load(controller.signal); return () => controller.abort() }, [revision])

  async function save() {
    if (!confirmation || inFlight.current) return
    inFlight.current = true
    setSaving(true)
    setNotice(null)
    try {
      const result = await authRequest<{ verifier: Verifier; changed: boolean }>(`/users/${confirmation.verifier.id}/supervisor`, {
        method: 'PATCH', body: JSON.stringify({ supervisor_id: confirmation.supervisor.id, expected_supervisor_id: confirmation.verifier.supervisor_id }),
      })
      setConfirmation(null)
      setData(previous => ({ ...previous, verifiers: previous.verifiers.map(verifier => verifier.id === result.verifier.id ? result.verifier : verifier) }))
      setDrafts({})
      setNotice({ text: result.changed ? `Supervisor actualizado para ${result.verifier.email}.` : 'La relación ya está guardada; no se duplicó el cambio.', error: false })
      await onSaved()
    } catch (error) { setConfirmation(null); await handleError(error) }
    finally { inFlight.current = false; setSaving(false) }
  }

  return <section className="admin-panel" aria-labelledby="supervision-title">
    <div className="admin-heading"><div><h2 id="supervision-title">Supervisores y verificadores</h2><p>Asigna la jerarquía entre personas. Los análisis previos se conservan.</p></div>
      <button className="secondary-button" onClick={() => { setNotice(null); void load() }} disabled={loading || saving || !!confirmation}>Actualizar jerarquía</button></div>
    {notice && <p role={notice.error ? 'alert' : 'status'} className={notice.error ? 'admin-error' : 'admin-success'}>{notice.text}</p>}
    {confirmation && <Confirmation title="Confirmar supervisor" busy={saving} confirmLabel="Confirmar asignación" cancelLabel="Cancelar asignación" onConfirm={() => void save()} onCancel={() => setConfirmation(null)}>
      <p>¿Asignar a {confirmation.supervisor.email} como supervisor de {confirmation.verifier.email}?</p>
      <p>Supervisor anterior: {confirmation.verifier.supervisor_email ?? 'Sin supervisor'}.</p>
    </Confirmation>}
    {loading && <p role="status">Cargando jerarquía…</p>}
    {!loading && <p className="supervision-choices">Supervisores disponibles: {data.supervisors.length ? data.supervisors.map(s => `${s.email}${s.is_active ? '' : ' (cuenta inactiva)'}`).join(' · ') : 'No hay usuarios con rol Supervisor/Editor.'}</p>}
    {!loading && data.verifiers.length === 0 && !notice?.error && <p>No hay verificadores registrados.</p>}
    {data.verifiers.length > 0 && <div className="admin-table-scroll" tabIndex={0} aria-label="Jerarquía de usuarios, desplazamiento horizontal disponible">
      <table className="admin-table"><thead><tr><th>Verificador</th><th>Supervisor vigente</th><th>Nuevo supervisor</th><th>Acción</th></tr></thead><tbody>
        {data.verifiers.map(verifier => {
          const selectedId = drafts[verifier.id] ?? verifier.supervisor_id ?? ''
          const selected = data.supervisors.find(supervisor => supervisor.id === selectedId)
          return <tr key={verifier.id} data-testid={`supervision-${verifier.email}`}>
            <td><strong>{verifier.email}</strong><small className="user-id">{verifier.id}</small>{verifier.is_demo && <span className="demo-chip">Demostración</span>}</td>
            <td>{verifier.supervisor_email ?? (verifier.supervisor_id ? 'Supervisor no disponible' : 'Sin supervisor')}</td>
            <td><select className="supervisor-select" aria-label={`Supervisor para ${verifier.email}`} value={selectedId} disabled={loading || saving || !!confirmation || data.supervisors.length === 0}
              onChange={event => setDrafts(previous => ({ ...previous, [verifier.id]: event.target.value }))}>
              <option value="" disabled>Seleccione supervisor</option>
              {data.supervisors.map(supervisor => <option key={supervisor.id} value={supervisor.id}>{supervisor.email}{supervisor.is_active ? '' : ' (inactivo)'}</option>)}
            </select></td>
            <td><button aria-label={`Guardar supervisor de ${verifier.email}`} disabled={loading || saving || !!confirmation || !selected || selectedId === verifier.supervisor_id}
              onClick={() => selected && setConfirmation({ verifier, supervisor: selected })}>Guardar supervisor</button></td>
          </tr>
        })}
      </tbody></table>
    </div>}
  </section>
}
