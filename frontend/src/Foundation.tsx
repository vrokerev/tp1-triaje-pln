import { useEffect, useState } from 'react'
import { checkConnection } from './api'
import type { ConnectionState } from './api'

const messages: Record<ConnectionState, { title: string; detail: string }> = {
  checking: { title: 'Comprobando servicios…', detail: 'Consultando el backend y la conexión con PostgreSQL.' },
  ready: { title: 'Entorno conectado', detail: 'El backend responde y PostgreSQL tiene aplicada la migración inicial.' },
  'api-only': { title: 'Base de datos no disponible', detail: 'La API responde. Revise PostgreSQL y ejecute las migraciones.' },
  offline: { title: 'Backend no disponible', detail: 'Inicie la API y compruebe la URL configurada antes de continuar.' },
}

export default function App() {
  const [state, setState] = useState<ConnectionState>('checking')
  useEffect(() => {
    const controller = new AbortController()
    void checkConnection(controller.signal).then(value => {
      if (!controller.signal.aborted) setState(value)
    })
    return () => controller.abort()
  }, [])

  async function refresh() {
    setState('checking')
    setState(await checkConnection())
  }

  return (
    <main>
      <header><span className="mark" aria-hidden="true">T</span><span>TRIAJE PLN <small>TP1 · Ingeniería de Software</small></span></header>
      <section className="intro">
        <p className="eyebrow">INCREMENTO INICIAL / HU-01 Y HU-02</p>
        <h1>Una base para construir<br />un triaje trazable.</h1>
        <p>Aplicación de apoyo a la revisión periodística. La decisión editorial corresponde siempre a una persona.</p>
      </section>
      <section className={`connection ${state}`} aria-live="polite" aria-busy={state === 'checking'}>
        <div className="status-icon" aria-hidden="true">{state === 'ready' ? '✓' : '·'}</div>
        <div><h2>{messages[state].title}</h2><p>{messages[state].detail}</p></div>
        <button onClick={() => void refresh()} disabled={state === 'checking'}>Comprobar conexión</button>
      </section>
      <section className="scope">
        <h2>Alcance de esta entrega</h2>
        <p>Estructura de React y FastAPI, configuración local y esquema relacional versionado.</p>
        <p className="muted">El registro de contenidos y análisis de PLN pertenecen a historias posteriores. Todavía no están disponibles. El acceso de usuarios está disponible en Inicio.</p>
      </section>
      <footer>Universidad Peruana de Ciencias Aplicadas · Proyecto TP1–ISW</footer>
    </main>
  )
}
