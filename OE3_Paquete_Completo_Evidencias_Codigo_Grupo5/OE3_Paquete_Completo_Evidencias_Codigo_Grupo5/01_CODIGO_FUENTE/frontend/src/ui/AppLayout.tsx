import { useEffect, useRef, useState } from 'react'
import type { ReactNode } from 'react'
import { Link, NavLink, useLocation } from 'react-router-dom'
import type { Identity } from '../auth-api'
import { keepDialogFocus } from './dialogFocus'

const common = [
  ['/inicio', 'Inicio', false], ['/bandeja', 'Bandeja', false],
  ['/nuevo-analisis', 'Nuevo análisis', false], ['/procesamiento', 'Procesamiento', false],
  ['/resultado', 'Resultado', false], ['/historial', 'Historial', false],
] as const

export default function AppLayout({ user, heading, children, actions }: {
  user: Identity | null; heading: string; children: ReactNode; actions?: ReactNode
}) {
  const menu = useRef<HTMLDialogElement>(null)
  const toggle = useRef<HTMLButtonElement>(null)
  const content = useRef<HTMLElement>(null)
  const location = useLocation()
  const [open, setOpen] = useState(false)
  function close() { menu.current?.close(); setOpen(false) }
  useEffect(() => {
    close()
    content.current?.focus({ preventScroll: true })
  }, [location.pathname])
  useEffect(() => {
    const media = window.matchMedia?.('(min-width: 901px)')
    const changed = () => { if (media?.matches) close() }
    media?.addEventListener('change', changed)
    return () => media?.removeEventListener('change', changed)
  }, [])
  function navigation() {
    return <nav aria-label="Navegación principal">
      {(user ? common.filter(([path]) => path !== '/nuevo-analisis' || user.role === 'VERIFIER') : [['/ingresar', 'Inicio', false] as const]).map(([path, label, pending]) =>
        <NavLink key={path} to={path} onClick={close}><span>{label}</span>{pending && <small>Pendiente</small>}</NavLink>)}
      {user?.role === 'SUPERVISOR' && <NavLink to="/supervision" onClick={close}><span>Supervisión</span><small>Pendiente</small></NavLink>}
      {user?.role === 'ADMIN' && <NavLink to="/administracion" onClick={close}>Administración</NavLink>}
      <Link to="/estado" onClick={close} className="environment-link">Estado del entorno</Link>
    </nav>
  }
  const brand = <Link to={user ? '/inicio' : '/ingresar'} className="brand" onClick={close}>TRIAJE PLN<span>Aplicación web</span></Link>
  return <div className="auth-layout">
    <a className="skip-link" href="#app-content">Saltar al contenido</a>
    <aside className="app-sidebar">{brand}{navigation()}<p className="sidebar-note">Apoyo al triaje periodístico.<br />La decisión es humana.</p></aside>
    <dialog ref={menu} id="mobile-navigation" className="mobile-drawer" aria-label="Menú de navegación" onKeyDown={keepDialogFocus} onClose={() => setOpen(false)}>
      <div className="drawer-top">{brand}<button autoFocus className="secondary-button" onClick={() => { close(); toggle.current?.focus() }}>Cerrar menú</button></div>
      {navigation()}
    </dialog>
    <main ref={content} id="app-content" className="auth-main" tabIndex={-1}>
      <header className="app-header">
        <button ref={toggle} className="menu-toggle secondary-button" aria-expanded={open} aria-controls="mobile-navigation" onClick={() => { menu.current?.showModal(); setOpen(true) }}>Menú</button>
        <span className="header-title">{heading}</span><div className="header-session"><span>{user?.role_label ?? 'Acceso seguro'}</span>{actions}</div>
      </header>
      {children}
    </main>
  </div>
}
