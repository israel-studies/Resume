/**
 * Candidate list of owned Applications, including closed Jobs and withdrawn rows.
 */

import { useEffect, useState } from 'react'
import {
  listMyApplications,
  submitJobApplication,
  withdrawApplication,
  type CandidateApplicationSummary,
} from '../applications/candidateApplicationsApi'
import { ApiError, getCandidateDashboard, logoutAccount, type DashboardView } from '../auth/authApi'
import { navigate } from '../navigation'
import { AppShell } from '../ui/AppShell'
import { hebrewApplicationStatus, hebrewDate, hebrewError } from '../ui/displayLabels'
import { StatusBadge } from '../ui/StatusBadge'

export function CandidateApplicationsPage() {
  const [view, setView] = useState<DashboardView | null>(null)
  const [applications, setApplications] = useState<CandidateApplicationSummary[] | null>(null)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [pendingId, setPendingId] = useState<number | null>(null)

  useEffect(() => {
    let cancelled = false
    Promise.all([getCandidateDashboard(), listMyApplications()])
      .then(([dashboard, rows]) => {
        if (cancelled) {
          return
        }
        setView(dashboard)
        setApplications(rows)
      })
      .catch((err) => {
        if (cancelled) {
          return
        }
        if (err instanceof ApiError && (err.status === 401 || err.status === 403)) {
          navigate('/login')
          return
        }
        setError(hebrewError(err, 'לא ניתן לטעון את המועמדויות.'))
      })
    return () => {
      cancelled = true
    }
  }, [])

  async function onLogout() {
    await logoutAccount().catch(() => undefined)
    navigate('/login')
  }

  async function onWithdraw(row: CandidateApplicationSummary) {
    if (!window.confirm('לבטל את המועמדות למשרה זו? המועמדות תישמר בהיסטוריה.')) {
      return
    }
    setError('')
    setNotice('')
    setPendingId(row.id)
    try {
      const withdrawn = await withdrawApplication(row.id)
      setApplications((current) =>
        (current ?? []).map((item) =>
          item.id === row.id ? { ...item, status: withdrawn.status } : item,
        ),
      )
      setNotice('המועמדות בוטלה.')
    } catch (err) {
      setError(hebrewError(err, 'לא ניתן לבטל את המועמדות.'))
    } finally {
      setPendingId(null)
    }
  }

  async function onResubmit(row: CandidateApplicationSummary) {
    setError('')
    setNotice('')
    setPendingId(row.id)
    try {
      const submitted = await submitJobApplication(row.job_id)
      setApplications((current) =>
        (current ?? []).map((item) =>
          item.id === row.id ? { ...item, status: submitted.status } : item,
        ),
      )
      setNotice('המועמדות הוגשה מחדש.')
    } catch (err) {
      setError(hebrewError(err, 'לא ניתן להגיש מועמדות מחדש.'))
    } finally {
      setPendingId(null)
    }
  }

  function actions(row: CandidateApplicationSummary) {
    const pending = pendingId === row.id
    return (
      <div className="button-row">
        {row.job_status === 'open' ? (
          <button
            type="button"
            className="secondary-button"
            onClick={() => navigate(`/candidate/jobs/${row.job_id}`)}
          >
            לצפייה במשרה
          </button>
        ) : null}
        {row.status === 'submitted' ? (
          <button type="button" className="danger-button" onClick={() => onWithdraw(row)} disabled={pending}>
            ביטול מועמדות
          </button>
        ) : null}
        {row.status === 'withdrawn' && row.job_status === 'open' ? (
          <button type="button" onClick={() => onResubmit(row)} disabled={pending}>
            הגשת מועמדות מחדש
          </button>
        ) : null}
      </div>
    )
  }

  if (error && view === null) {
    return (
      <main className="page-message">
        <p className="form-error" role="alert">{error}</p>
      </main>
    )
  }

  if (view === null || applications === null) {
    return (
      <main className="page-message">
        <p>טוען…</p>
      </main>
    )
  }

  return (
    <AppShell mode="candidate" email={view.email} current="applications" onLogout={onLogout}>
      <header className="page-header">
        <div>
          <h1>המועמדויות שלי</h1>
          <p>כאן מופיעות כל המועמדויות שהגשת, כולל משרות שנסגרו ומועמדויות שבוטלו.</p>
        </div>
      </header>
      {error ? <p className="form-error" role="alert">{error}</p> : null}
      {notice ? <p className="form-success" role="status">{notice}</p> : null}
      {applications.length === 0 ? (
        <section className="empty-state">
          <h2>אין מועמדויות עדיין</h2>
          <p>כשתגישו מועמדות למשרה פתוחה, היא תופיע כאן למעקב.</p>
          <button type="button" onClick={() => navigate('/candidate')}>
            חיפוש משרות
          </button>
        </section>
      ) : (
        <>
          <div className="jobs-table-wrap">
            <table className="jobs-table">
              <thead>
                <tr>
                  <th>משרה</th>
                  <th>מיקום</th>
                  <th>סטטוס משרה</th>
                  <th>סטטוס מועמדות</th>
                  <th>הוגשה</th>
                  <th>פעולות</th>
                </tr>
              </thead>
              <tbody>
                {applications.map((row) => (
                  <tr key={row.id}>
                    <td>{row.job_title}</td>
                    <td>{row.job_location}</td>
                    <td>
                      <StatusBadge status={row.job_status} />
                    </td>
                    <td>{hebrewApplicationStatus(row.status)}</td>
                    <td>{hebrewDate(row.created_at)}</td>
                    <td>
                      <div className="table-actions">{actions(row)}</div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <ul className="job-cards">
            {applications.map((row) => (
              <li key={row.id} className="job-card">
                <div className="job-card-top">
                  <h2>{row.job_title}</h2>
                  <StatusBadge status={row.job_status} />
                </div>
                <p>{row.job_location}</p>
                <p>סטטוס מועמדות: {hebrewApplicationStatus(row.status)}</p>
                <p className="muted">הוגשה: {hebrewDate(row.created_at)}</p>
                {actions(row)}
              </li>
            ))}
          </ul>
        </>
      )}
    </AppShell>
  )
}
