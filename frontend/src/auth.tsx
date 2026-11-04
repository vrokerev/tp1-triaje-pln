import { createContext, useContext, useEffect, useState } from 'react'
import type { FormEvent, ReactNode } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import Administration from './Administration'
import { ApiError, authRequest } from './auth-api'
import type { Identity, Role } from './auth-api'

interface AuthContextValue {
  user: Identity | null
  loading: boolean
  setUser: (user: Identity | null) => void
}
const Context = createContext<AuthContextValue>({ user: null, loading: true, setUser: () => {} })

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

function Shell({ children, heading = 'Inicio' }: { children: ReactNode; heading?: string }) {
  const { user } = useContext(Context)
  return <div className="auth-layout">
    <aside className="auth-side"><Link to="/" className="brand">TRIAJE PLN<span>Aplicación web</span></Link>
      <div className="side-copy"><p>Revisión con criterio humano.</p><small>Una herramienta para apoyar el triaje periodístico y conservar su trazabilidad.</small></div>
      <Link to="/estado">Estado del entorno</Link>
      {user?.role === 'ADMIN' && <Link to="/administracion" className="admin-nav">Administración</Link>}
    </aside>
    <div className="auth-main"><header>{heading} <span>TP1 · Ingeniería de Software</span></header>{children}</div>
  </div>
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
        <small>* Campos obligatorios</small>
      </form>
    </div>
    <p className="editorial-note">La recomendación automática apoya la priorización.<br />La decisión editorial corresponde al profesional.</p>
  </section></Shell>
}

export function ProtectedArea({ role }: { role: Role }) {
  const navigate = useNavigate()
  const { user, loading, setUser } = useContext(Context)
  const [state, setState] = useState<'checking' | 'allowed' | 'forbidden' | 'error'>('checking')
  const [logoutError, setLogoutError] = useState('')
  const [busy, setBusy] = useState(false)
  useEffect(() => {
    setState('checking')
    if (!user) return
    const controller = new AbortController()
    void authRequest<{ user: Identity }>(`/access/${role}`, { signal: controller.signal }).then(result => {
      if (!controller.signal.aborted) { setUser(result.user); setState('allowed') }
    }).catch(error => {
      if (controller.signal.aborted) return
      if (error instanceof ApiError && error.status === 401) setUser(null)
      else setState(error instanceof ApiError && error.status === 403 ? 'forbidden' : 'error')
    })
    return () => controller.abort()
  }, [role, user?.id, user?.role])
  if (loading) return <Shell><p className="auth-loading">Comprobando sesión…</p></Shell>
  if (!user) return <Navigate to="/ingresar" replace />

  async function recheckPermission() {
    try {
      const fresh = await authRequest<Identity>('/auth/me')
      setUser(fresh)
      if (fresh.role !== role) navigate(fresh.destination, { replace: true })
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

  return <Shell heading={role === 'ADMIN' ? 'Administración' : 'Inicio'}><section className="role-section">
    <div className="role-top"><div><p className="access-caption">ACCESO AUTENTICADO</p><p>{user.email}</p></div>
      <button onClick={() => void logout()} disabled={busy}>{busy ? 'Cerrando…' : 'Cerrar sesión'}</button></div>
    {state === 'checking' && <p role="status">Verificando permiso con el servidor…</p>}
    {state === 'allowed' && user.role === role && <><div className="role-card"><h1>Área de {user.role_label}</h1><p>Sesión iniciada correctamente.</p>
      {user.is_demo && <p className="demo-label">Cuenta local de demostración · Datos de prueba</p>}
      {role !== 'ADMIN' && <p>La autenticación está disponible. Las funciones operativas se incorporarán en las siguientes historias autorizadas.</p>}</div>
      {role === 'ADMIN' && <Administration onPermissionChange={recheckPermission} />}</>}
    {state === 'forbidden' && <div role="alert" className="role-card"><h1>Acceso no autorizado</h1><p>Su rol no permite abrir esta área.</p><Link to={user.destination}>Volver a mi área</Link></div>}
    {state === 'error' && <p role="alert">No se pudo verificar el acceso. Compruebe su conexión y vuelva a cargar.</p>}
    {logoutError && <p role="alert">{logoutError}</p>}
  </section></Shell>
}
