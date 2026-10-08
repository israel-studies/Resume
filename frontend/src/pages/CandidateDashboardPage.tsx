/**
 * Candidate-mode dashboard after an authenticated Candidate login.
 */

import { useEffect, useState } from 'react'
import {
  ApiError,
  getCandidateDashboard,
  logoutAccount,
  type DashboardView,
} from '../auth/authApi'
import { navigate } from '../navigation'
import { AppShell } from '../ui/AppShell'
import { hebrewError } from '../ui/displayLabels'

export function CandidateDashboardPage() {
  const [view, setView] = useState<DashboardView | null>(null)
  const [error, setError] = useState('')

  useEffect(() => {
    let cancelled = false
    getCandidateDashboard()
      .then((data) => {
        if (!cancelled) {
          setView(data)
        }
      })
      .catch((err) => {
        if (cancelled) {
          return
        }
        if (err instanceof ApiError && (err.status === 401 || err.status === 403)) {
          navigate('/login')
          return
        }
        setError(hebrewError(err, 'לא ניתן לטעון את לוח הבקרה.'))
      })
    return () => {
      cancelled = true
    }
  }, [])

  async function onLogout() {
    await logoutAccount().catch(() => undefined)
    navigate('/login')
  }

  if (error) {
    return (
      <main className="page-message">
        <p className="form-error" role="alert">{error}</p>
      </main>
    )
  }

  if (view === null) {
    return (
      <main className="page-message">
        <p>טוען…</p>
      </main>
    )
  }

  return (
    <AppShell mode="candidate" email={view.email} current="dashboard" onLogout={onLogout}>
      <header className="page-header">
        <div>
          <h1>אזור המועמד</h1>
          <p>כאן יופיעו חיפוש משרות והמועמדויות שלך בשלבים הבאים.</p>
        </div>
      </header>
      <section className="empty-state">
        <h2>חיפוש המשרות עדיין לא זמין</h2>
        <p>
          מסך זה שמור למועמדים בלבד. חיפוש משרות והגשת מועמדות יתווספו בשלב מאוחר יותר.
        </p>
      </section>
    </AppShell>
  )
}
