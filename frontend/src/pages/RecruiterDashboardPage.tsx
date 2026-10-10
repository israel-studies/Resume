/**
 * Recruiter dashboard with the owned Job list and create action.
 */

import { useEffect, useState } from 'react'
import {
  ApiError,
  getRecruiterDashboard,
  logoutAccount,
  type DashboardView,
} from '../auth/authApi'
import { listOwnedJobs, type Job } from '../jobs/jobsApi'
import { navigate } from '../navigation'
import { AppShell } from '../ui/AppShell'
import { hebrewDate, hebrewError } from '../ui/displayLabels'
import { StatusBadge } from '../ui/StatusBadge'

export function RecruiterDashboardPage() {
  const [view, setView] = useState<DashboardView | null>(null)
  const [jobs, setJobs] = useState<Job[] | null>(null)
  const [error, setError] = useState('')

  useEffect(() => {
    let cancelled = false
    Promise.all([getRecruiterDashboard(), listOwnedJobs()])
      .then(([dashboard, ownedJobs]) => {
        if (!cancelled) {
          setView(dashboard)
          setJobs(ownedJobs)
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

  if (view === null || jobs === null) {
    return (
      <main className="page-message">
        <p>טוען…</p>
      </main>
    )
  }

  return (
    <AppShell mode="recruiter" email={view.email} current="dashboard" onLogout={onLogout}>
      <header className="page-header">
        <div>
          <h1>ניהול משרות</h1>
          <p>צור ונהל את המשרות שלך במקום אחד</p>
        </div>
        <button type="button" onClick={() => navigate('/recruiter/jobs/new')}>
          + משרה חדשה
        </button>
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
