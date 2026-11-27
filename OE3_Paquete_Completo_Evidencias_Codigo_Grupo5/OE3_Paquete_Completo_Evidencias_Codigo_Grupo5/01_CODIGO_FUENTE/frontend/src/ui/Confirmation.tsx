import { useEffect, useId, useRef } from 'react'
import type { ReactNode } from 'react'
import { keepDialogFocus } from './dialogFocus'

export default function Confirmation({ title, children, busy, confirmLabel, cancelLabel = 'Cancelar', onConfirm, onCancel }: {
  title: string; children: ReactNode; busy: boolean; confirmLabel: string; cancelLabel?: string; onConfirm: () => void; onCancel: () => void
}) {
  const ref = useRef<HTMLDialogElement>(null)
  // Capturar durante render, antes de que el commit deshabilite el botón de origen.
  const returnFocus = useRef(document.activeElement as HTMLElement | null)
  const id = useId()
  useEffect(() => {
    const previous = returnFocus.current
    const dialog = ref.current
    dialog?.showModal()
    return () => {
      dialog?.close()
      if (previous?.isConnected && !previous.hasAttribute('disabled')) previous.focus()
      else document.querySelector<HTMLElement>('#app-content')?.focus({ preventScroll: true })
    }
  }, [])
  return <dialog ref={ref} role="alertdialog" aria-modal="true" aria-labelledby={id} aria-describedby={`${id}-detail`} className="confirmation-dialog" onKeyDown={keepDialogFocus} onCancel={event => { event.preventDefault(); if (!busy) onCancel() }}>
    <h3 id={id}>{title}</h3><div id={`${id}-detail`}>{children}</div>
    <div className="dialog-actions"><button className="secondary-button" autoFocus onClick={onCancel} disabled={busy}>{cancelLabel}</button>
      <button onClick={onConfirm} disabled={busy}>{busy ? 'Guardando…' : confirmLabel}</button></div>
  </dialog>
}
