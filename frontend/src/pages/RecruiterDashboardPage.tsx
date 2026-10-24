/**
 * Recruiter dashboard listing owned Jobs and their active-applicant counts.
 */

import { useEffect, useState } from 'react'
import {
  ApiError,
  getRecruiterDashboard,
  logoutAccount,
  type RecruiterDashboardView,
} from '../auth/authApi'
import { navigate } from '../navigation'
import { AppShell } from '../ui/AppShell'
import { hebrewDate, hebrewError } from '../ui/displayLabels'
import { StatusBadge } from '../ui/StatusBadge'

export function RecruiterDashboardPage() {
  const [view, setView] = useState<RecruiterDashboardView | null>(null)
  const [error, setError] = useState('')

  useEffect(() => {
    let cancelled = false
    getRecruiterDashboard()
      .then((dashboard) => {
        if (!cancelled) {
          setView(dashboard)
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

  const { jobs, summary } = view

  return (
    <AppShell mode="recruiter" email={view.email} current="dashboard" onLogout={onLogout}>
      <header className="page-header">
        <div>
          <h1>ניהול משרות</h1>
          <p>צור ונהל את המשרות שלך במקום אחד</p>
          <p className="muted">
            משרות פתוחות: {summary.open_jobs} · מועמדים פעילים במשרות פתוחות: {summary.open_job_applicants}
          </p>
        </div>
      </header>

      {jobs.length === 0 ? (
        <section className="empty-state">
          <h2>אין משרות עדיין</h2>
          <p>כשתפרסמו משרה ראשונה, היא תופיע כאן לניהול ולמעקב.</p>
          <button type="button" onClick={() => navigate('/recruiter/jobs/new')}>
            יצירת משרה ראשונה
          </button>
        </section>
      ) : (
        <>
          <div className="jobs-table-wrap">
            <table className="jobs-table">
              <thead>
                <tr>
                  <th>כותרת</th>
                  <th>מיקום</th>
                  <th>סטטוס</th>
                  <th>מועמדים פעילים</th>
                  <th>עודכן</th>
                  <th>פעולות</th>
                </tr>
              </thead>
              <tbody>
                {jobs.map((job) => (
                  <tr key={job.id}>
                    <td>{job.title}</td>
                    <td>{job.location}</td>
                    <td>
                      <StatusBadge status={job.status} />
                    </td>
                    <td>{job.applicant_count}</td>
                    <td>{hebrewDate(job.updated_at)}</td>
                    <td>
                      <div className="table-actions job-table-actions">
                        <button
                          type="button"
                          className="secondary-button"
                          onClick={() => navigate(`/recruiter/jobs/${job.id}`)}
                        >
                          צפייה
                        </button>
                        <button
                          type="button"
                          onClick={() => navigate(`/recruiter/jobs/${job.id}/applicants`)}
                        >
                          צפייה במועמדים
                        </button>
                        <button
                          type="button"
                          className="secondary-button"
                          onClick={() => navigate(`/recruiter/jobs/${job.id}/edit`)}
                        >
                          עריכה
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <ul className="job-cards">
            {jobs.map((job) => (
              <li key={job.id} className="job-card">
                <div className="job-card-top">
                  <h2>{job.title}</h2>
                  <StatusBadge status={job.status} />
                </div>
                <p>{job.location}</p>
                <p>מועמדים פעילים: {job.applicant_count}</p>
                <p className="muted">עודכן לאחרונה: {hebrewDate(job.updated_at)}</p>
                <div className="button-row">
                  <button type="button" className="secondary-button" onClick={() => navigate(`/recruiter/jobs/${job.id}`)}>
                    צפייה
                  </button>
                  <button type="button" onClick={() => navigate(`/recruiter/jobs/${job.id}/applicants`)}>
                    צפייה במועמדים
                  </button>
                  <button type="button" className="secondary-button" onClick={() => navigate(`/recruiter/jobs/${job.id}/edit`)}>
                    עריכה
                  </button>
                </div>
              </li>
            ))}
          </ul>
        </>
      )}
    </AppShell>
  )
}
