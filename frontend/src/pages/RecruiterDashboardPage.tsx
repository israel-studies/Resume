/**
 * Recruiter-mode dashboard after an authenticated Recruiter login.
 */

import { useEffect, useState } from 'react'
import {
  ApiError,
  getRecruiterDashboard,
  logoutAccount,
  type DashboardView,
} from '../auth/authApi'
import { navigate } from '../navigation'

export function RecruiterDashboardPage() {
  const [view, setView] = useState<DashboardView | null>(null)
  const [error, setError] = useState('')

  useEffect(() => {
    let cancelled = false
    getRecruiterDashboard()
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
        setError(err instanceof Error ? err.message : 'Unable to load dashboard')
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
      <main className="dashboard-page">
        <p className="form-error">{error}</p>
      </main>
    )
  }

  if (view === null) {
    return (
      <main className="dashboard-page">
        <p>Loading…</p>
      </main>
    )
  }

  return (
    <main className="dashboard-page">
      <header className="dashboard-header">
        <div>
          <h1>{view.title}</h1>
          <p>
            Signed in as <strong>{view.email}</strong> in {view.mode} mode.
          </p>
        </div>
        <button type="button" onClick={onLogout}>
          Log out
        </button>
      </header>
      <section className="dashboard-panel">
        <p>
          This is the Recruiter experience. Job management and applicant
          review will be added in a later phase.
        </p>
      </section>
    </main>
  )
}
