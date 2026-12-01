import { createContext, useContext, useEffect, useState } from 'react'
import type { FormEvent, ReactNode } from 'react'
import { Link, Navigate, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import Administration from './Administration'
import { ApiError, authRequest } from './auth-api'
import type { Identity, Role } from './auth-api'
import AppLayout from './ui/AppLayout'
import PendingView, { pendingViews } from './ui/PendingView'
import type { PendingViewKey } from './ui/PendingView'
import TextRegistration from './TextRegistration'
import ContentDetail from './ContentDetail'
import AnalysisCollection from './AnalysisCollection'
import NormalizedResult from './NormalizedResult'
import SupervisionPanel from './SupervisionPanel'

interface AuthContextValue {
  user: Identity | null
  loading: boolean
  setUser: (user: Identity | null) => void
}
const Context = createContext<AuthContextValue>({ user: null, loading: true, setUser: () => {} })
export function useAuth() { return useContext(Context) }

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<Identity | null>(null)
  const [loading, setLoading] = useState(true)
  useEffect(() => {
    const controller = new AbortController()
    const channel = typeof BroadcastChannel !== 'undefined' ? new BroadcastChannel('tp1-auth') : null
    if (channel) channel.onmessage = event => { if (event.data === 'logout') setUser(null) }
    void authRequest<Identity>('/auth/me', { signal: controller.signal }).then(result => {
      if (!controller.signal.aborted) setUser(result)
    }).catch(() => {
      if (!controller.signal.aborted) setUser(null)
    }).finally(() => { if (!controller.signal.aborted) setLoading(false) })
    return () => { controller.abort(); channel?.close() }
  }, [])
  return <Context.Provider value={{ user, loading, setUser }}>{children}</Context.Provider>
}

function Shell({ children, heading = 'Inicio', actions }: { children: ReactNode; heading?: string; actions?: ReactNode }) {
  const { user } = useContext(Context)
  return <AppLayout user={user} heading={heading} actions={actions}>{children}</AppLayout>
}

export function Login() {
  const { user, loading, setUser } = useContext(Context)
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [errors, setErrors] = useState<{ email?: string; password?: string }>({})
  const [message, setMessage] = useState('')
  const [busy, setBusy] = useState(false)
  if (loading) return <Shell><p className="auth-loading" role="status">Comprobando sesión…</p></Shell>
  if (user) return <Navigate to={user.destination} replace />

  async function submit(event: FormEvent) {
    event.preventDefault()
    if (busy) return
    const next = {
      email: !email.trim() ? 'El correo es obligatorio' : !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email.trim()) ? 'Ingrese un correo válido' : undefined,
      password: !password ? 'La contraseña es obligatoria' : undefined,
    }
    setErrors(next)
    setMessage('')
    if (next.email || next.password) return
    setBusy(true)
    try {
      const result = await authRequest<Identity>('/auth/login', { method: 'POST', body: JSON.stringify({ email, password }) })
      setPassword('')
      setUser(result)
    } catch (error) {
      setPassword('')
      setMessage(error instanceof ApiError ? error.message : 'No hay conexión con el servidor. Inténtelo nuevamente.')
    } finally { setBusy(false) }
  }

  return <Shell><section className="login-section">
    <p className="access-caption">ACCESO AL SISTEMA</p>
    <div className="login-card"><h1>Bienvenido</h1><p>Inicia sesión para continuar</p>
      <form noValidate onSubmit={event => void submit(event)}>
        <label htmlFor="email">Correo electrónico <span aria-hidden="true">*</span></label>
        <input id="email" name="email" type="email" autoComplete="username" required maxLength={320}
          value={email} onChange={event => setEmail(event.target.value)} aria-invalid={!!errors.email}
          aria-describedby={errors.email ? 'email-error' : undefined} disabled={busy} />
        {errors.email && <p id="email-error" className="field-error">{errors.email}</p>}
        <label htmlFor="password">Contraseña <span aria-hidden="true">*</span></label>
        <input id="password" name="password" type="password" autoComplete="current-password" required maxLength={1024}
          value={password} onChange={event => setPassword(event.target.value)} aria-invalid={!!errors.password}
          aria-describedby={errors.password ? 'password-error' : undefined} disabled={busy} />
        {errors.password && <p id="password-error" className="field-error">{errors.password}</p>}
        {message && <p role="alert" className="login-error">{message}</p>}
        <button type="submit" disabled={busy}>{busy ? 'Ingresando…' : 'Ingresar'}</button>
        <button type="button" className="secondary-button" onClick={() => {}}>Crear cuenta</button>
        <small>* Campos obligatorios</small>
      </form>
    </div>
    <p className="editorial-note">La recomendación automática apoya la priorización.<br />La decisión editorial corresponde al profesional.</p>
  </section></Shell>
}

export function ProtectedArea({ role, view }: { role?: Role; view?: PendingViewKey | 'inicio' | 'nuevo-analisis' | 'content-detail' }) {
  const navigate = useNavigate()
  const params = useParams()
  const [query] = useSearchParams()
  const { user, loading, setUser } = useContext(Context)
  const accessRole = role ?? user?.role
  const [state, setState] = useState<'checking' | 'allowed' | 'forbidden' | 'error'>('checking')
  const [logoutError, setLogoutError] = useState('')
  const [busy, setBusy] = useState(false)
  useEffect(() => {
    setState('checking')
    if (!user) return
    const controller = new AbortController()
    void authRequest<{ user: Identity }>(`/access/${accessRole}`, { signal: controller.signal }).then(result => {
      if (!controller.signal.aborted) { setUser(result.user); setState('allowed') }
    }).catch(error => {
      if (controller.signal.aborted) return
      if (error instanceof ApiError && error.status === 401) setUser(null)
      else setState(error instanceof ApiError && error.status === 403 ? 'forbidden' : 'error')
    })
    return () => controller.abort()
  }, [accessRole, user?.id, user?.role, view])
  if (loading) return <Shell><p className="auth-loading">Comprobando sesión…</p></Shell>
  if (!user) return <Navigate to="/ingresar" replace />

  async function recheckPermission() {
    try {
      const fresh = await authRequest<Identity>('/auth/me')
      setUser(fresh)
      if (role && fresh.role !== role) navigate(fresh.destination, { replace: true })
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) setUser(null)
    }
  }

  async function logout() {
    if (busy) return
    setBusy(true)
    setLogoutError('')
    try {
      await authRequest('/auth/logout', { method: 'POST' })
      setUser(null)
      if (typeof BroadcastChannel !== 'undefined') {
        const channel = new BroadcastChannel('tp1-auth')
        channel.postMessage('logout')
        channel.close()
      }
    } catch { setLogoutError('No se pudo cerrar la sesión. Compruebe la conexión y vuelva a intentarlo.') }
    finally { setBusy(false) }
  }

  const heading = view === 'content-detail' ? 'Contenido registrado' : view === 'nuevo-analisis' ? 'Nuevo análisis' : view && view !== 'inicio' ? pendingViews[view].title : role === 'ADMIN' ? 'Administración' : role === 'SUPERVISOR' ? 'Supervisión' : 'Inicio'
  return <Shell heading={heading} actions={<button onClick={() => void logout()} disabled={busy}>{busy ? 'Cerrando…' : 'Cerrar sesión'}</button>}><section className="role-section">
    <div className="role-top"><div><p className="access-caption">ACCESO AUTENTICADO</p><p>{user.email}</p></div></div>
    {state === 'checking' && <p role="status">Verificando permiso con el servidor…</p>}
    {state === 'allowed' && user.role === accessRole && <>
      {view === 'nuevo-analisis' ? <TextRegistration /> : view === 'content-detail' ? <ContentDetail contentId={params.contentId ?? ''} /> : view === 'procesamiento' && query.get('contenido') ? <ContentDetail contentId={query.get('contenido')!} processing /> : view === 'resultado' && query.get('analisis') ? <NormalizedResult analysisId={query.get('analisis')!} /> : (view === 'bandeja' || view === 'historial') ? user.role === 'VERIFIER' ? <AnalysisCollection history={view === 'historial'} /> : <div className="role-card" role="alert"><h1>{pendingViews[view].title}</h1><p>Esta consulta requiere el rol Verificador. Su rol conserva sus permisos actuales.</p></div> : view && view !== 'inicio' ? <PendingView view={view} /> : <><div className="role-card"><h1>{view === 'inicio' ? 'Inicio' : `Área de ${user.role_label}`}</h1><p>Sesión iniciada correctamente.</p>
      {user.is_demo && <p className="demo-label">Cuenta local de demostración · Datos de prueba</p>}
      <p>Tu sesión está activa. {role === 'ADMIN' ? 'Gestiona usuarios, roles y supervisores desde Administración.' : 'Las funciones de análisis y revisión se incorporarán en las siguientes historias autorizadas.'}</p></div>
      {role === 'ADMIN' && !view && <Administration onPermissionChange={recheckPermission} />}
      {role === 'SUPERVISOR' && !view && <SupervisionPanel />}
      {(view === 'inicio' || role === 'VERIFIER') && <div className="workspace-links"><Link to="/bandeja">Explorar Bandeja <small>Consultar registros propios</small></Link>{user.role === 'VERIFIER' && <Link to="/nuevo-analisis">Nuevo análisis <small>Registrar texto</small></Link>}<Link to="/historial">Explorar Historial <small>Registro cronológico</small></Link><Link to={user.destination}>Ir a mi área <small>{user.role_label}</small></Link></div>}
      </>}</>}
    {state === 'forbidden' && <div role="alert" className="role-card"><h1>Acceso no autorizado</h1><p>Su rol no permite abrir esta área.</p><Link to={user.destination}>Volver a mi área</Link></div>}
    {state === 'error' && <p role="alert">No se pudo verificar el acceso. Compruebe su conexión y vuelva a cargar.</p>}
    {logoutError && <p role="alert">{logoutError}</p>}
  </section></Shell>
}
