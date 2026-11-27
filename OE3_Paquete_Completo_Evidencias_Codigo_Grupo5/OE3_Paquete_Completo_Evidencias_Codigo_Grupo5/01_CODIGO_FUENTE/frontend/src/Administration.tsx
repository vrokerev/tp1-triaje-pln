import { useEffect, useRef, useState } from 'react'
import { ApiError, authRequest } from './auth-api'
import type { Role } from './auth-api'
import Supervision from './Supervision'
import Confirmation from './ui/Confirmation'
import './administration.css'
import AdminOperationalPanel from './AdminOperationalPanel'

export const roleLabels: Record<Role, string> = { VERIFIER: 'Verificador', SUPERVISOR: 'Supervisor/Editor', ADMIN: 'Administrador' }
interface UserSummary { id: string; email: string; role: Role; role_label: string; is_active: boolean; is_demo: boolean }
interface RoleEvent { id: string; actor_id: string; actor_email: string | null; user_id: string; user_email: string | null; old_role: Role; new_role: Role; created_at: string }
interface Props { onPermissionChange: () => Promise<void> }

export default function Administration({ onPermissionChange }: Props) {
  const [users, setUsers] = useState<UserSummary[]>([])
  const [history, setHistory] = useState<RoleEvent[]>([])
  const [drafts, setDrafts] = useState<Record<string, Role>>({})
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [notice, setNotice] = useState<{ text: string; error: boolean } | null>(null)
  const [confirmation, setConfirmation] = useState<{ user: UserSummary; role: Role } | null>(null)
  const inFlight = useRef(false)
  const [revision, setRevision] = useState(0)
  const [hasLoaded, setHasLoaded] = useState(false)

  async function handleError(error: unknown) {
    setNotice({ text: error instanceof ApiError ? error.message : 'No se pudo conectar con el servidor.', error: true })
    if (error instanceof ApiError && [401, 403].includes(error.status)) {
      setUsers([])
      setHistory([])
      await onPermissionChange()
    }
  }

  async function load(signal?: AbortSignal) {
    setLoading(true)
    try {
      const [nextUsers, nextHistory] = await Promise.all([
        authRequest<UserSummary[]>('/users', { signal }), authRequest<RoleEvent[]>('/users/role-history', { signal }),
      ])
      if (signal?.aborted) return
      setUsers(nextUsers)
      setHistory(nextHistory)
      setDrafts({})
      setRevision(previous => previous + 1)
      setHasLoaded(true)
    } catch (error) { if (!signal?.aborted) await handleError(error) }
    finally { if (!signal?.aborted) setLoading(false) }
  }
  useEffect(() => { const controller = new AbortController(); void load(controller.signal); return () => controller.abort() }, [])

  async function save() {
    if (!confirmation || inFlight.current) return
    inFlight.current = true
    setSaving(true)
    setNotice(null)
    try {
      const result = await authRequest<{ user: UserSummary; changed: boolean }>(`/users/${confirmation.user.id}/role`, {
        method: 'PATCH', body: JSON.stringify({ role: confirmation.role, expected_role: confirmation.user.role }),
      })
      setConfirmation(null)
      setNotice({ text: result.changed ? `Rol actualizado para ${result.user.email}.` : 'El usuario ya tiene el rol seleccionado; no se duplicó el cambio.', error: false })
      await onPermissionChange()
      await load()
    } catch (error) { setConfirmation(null); await handleError(error) }
    finally { inFlight.current = false; setSaving(false) }
  }

  return <><AdminOperationalPanel /><div className="admin-panel">
    <div className="admin-heading"><div><h2>Usuarios y roles</h2><p>Gestiona los permisos de las cuentas registradas.</p></div>
      <button className="secondary-button" onClick={() => { setNotice(null); void load() }} disabled={loading || saving}>Actualizar lista</button></div>
    {notice && <p role={notice.error ? 'alert' : 'status'} className={notice.error ? 'admin-error' : 'admin-success'}>{notice.text}</p>}
    {confirmation && <Confirmation title="Confirmar cambio de rol" busy={saving} confirmLabel="Confirmar cambio" onConfirm={() => void save()} onCancel={() => setConfirmation(null)}>
      <p>¿Cambiar a <strong>{confirmation.user.email}</strong> de {roleLabels[confirmation.user.role]} a {roleLabels[confirmation.role]}?</p>
      <p>Los permisos nuevos se aplicarán a sus siguientes solicitudes.</p>
    </Confirmation>}
    {loading && <p role="status">Cargando usuarios e historial…</p>}
    {!loading && users.length === 0 && !notice?.error && <p>No hay usuarios registrados.</p>}
    {users.length > 0 && <div className="admin-table-scroll" tabIndex={0} aria-label="Tabla de usuarios, desplazamiento horizontal disponible">
      <table className="admin-table"><thead><tr><th>Usuario e identificador</th><th>Rol actual</th><th>Estado</th><th>Nuevo rol</th><th>Acción</th></tr></thead><tbody>
        {users.map(user => <tr key={user.id} data-testid={`user-${user.email}`}>
          <td><strong>{user.email}</strong><small className="user-id">{user.id}</small>{user.is_demo && <span className="demo-chip">Demostración</span>}</td>
          <td>{user.role_label}</td><td><span className={user.is_active ? 'account-active' : 'account-inactive'}>{user.is_active ? 'Activa' : 'Inactiva'}</span></td>
          <td><select aria-label={`Nuevo rol para ${user.email}`} value={drafts[user.id] ?? user.role}
            disabled={saving || !!confirmation || loading} onChange={event => setDrafts(previous => ({ ...previous, [user.id]: event.target.value as Role }))}>
            {Object.entries(roleLabels).map(([value, label]) => <option value={value} key={value}>{label}</option>)}
          </select></td>
          <td><button aria-label={`Guardar rol de ${user.email}`} disabled={saving || loading || !!confirmation || (drafts[user.id] ?? user.role) === user.role}
            onClick={() => setConfirmation({ user, role: drafts[user.id] ?? user.role })}>Guardar</button></td>
        </tr>)}
      </tbody></table>
    </div>}
    <section className="role-history"><h2>Historial de cambios de roles</h2><p>Últimos 100 cambios efectivos · hora de Perú</p>
      {!loading && history.length === 0 && <p>No hay cambios de roles registrados.</p>}
      {history.length > 0 && <div className="admin-table-scroll" tabIndex={0} aria-label="Historial de cambios, desplazamiento horizontal disponible">
        <table className="admin-table"><thead><tr><th>Fecha y hora</th><th>Administrador</th><th>Usuario</th><th>Rol anterior</th><th>Nuevo rol</th></tr></thead><tbody>
          {history.map(event => <tr key={event.id}><td>{new Intl.DateTimeFormat('es-PE', { dateStyle: 'short', timeStyle: 'medium', timeZone: 'America/Lima' }).format(new Date(event.created_at))}</td>
            <td>{event.actor_email ?? event.actor_id}</td><td>{event.user_email ?? event.user_id}</td><td>{roleLabels[event.old_role]}</td><td>{roleLabels[event.new_role]}</td></tr>)}
        </tbody></table>
      </div>}
    </section>
  </div>{hasLoaded && <Supervision revision={revision} onPermissionChange={onPermissionChange} onSaved={load} />}</>
}
