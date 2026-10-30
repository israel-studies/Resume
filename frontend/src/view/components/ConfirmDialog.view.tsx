/**
 * In-app confirmation dialog that replaces the browser's window.confirm.
 */

import { useEffect, useRef } from 'react'
import { createRoot } from 'react-dom/client'

type ConfirmDialogProps = {
  message: string
  onClose: (confirmed: boolean) => void
}

function ConfirmDialog({ message, onClose }: ConfirmDialogProps) {
  const dialogRef = useRef<HTMLDialogElement>(null)

  useEffect(() => {
    dialogRef.current?.showModal()
  }, [])

  return (
    <dialog
      ref={dialogRef}
      className="confirm-dialog"
      dir="rtl"
      onCancel={(event) => {
        event.preventDefault()
        onClose(false)
      }}
    >
      <p className="confirm-dialog-message">{message}</p>
      <div className="button-row">
        <button type="button" autoFocus onClick={() => onClose(true)}>
          אישור
        </button>
        <button type="button" className="secondary-button" onClick={() => onClose(false)}>
          ביטול
        </button>
      </div>
    </dialog>
  )
}

export function confirmDialog(message: string): Promise<boolean> {
  return new Promise((resolve) => {
    const container = document.createElement('div')
    document.body.appendChild(container)
    const root = createRoot(container)
    root.render(
      <ConfirmDialog
        message={message}
        onClose={(confirmed) => {
          root.unmount()
          container.remove()
          resolve(confirmed)
        }}
      />,
    )
  })
}
