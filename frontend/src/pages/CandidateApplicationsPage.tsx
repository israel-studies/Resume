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
import { FilterChips } from '../ui/FilterChips'
import { ALL, countOptions } from '../ui/filters'
import { hebrewApplicationStatus, hebrewDate, hebrewError } from '../ui/displayLabels'
import { StatusBadge } from '../ui/StatusBadge'

const STATUS_OPTIONS = [
  { value: 'submitted', label: 'הוגשה' },
  { value: 'accepted', label: 'התקבלה' },
  { value: 'rejected', label: 'נדחתה' },
  { value: 'withdrawn', label: 'בוטלה' },
]
const JOB_STATUS_OPTIONS = [
  { value: 'open', label: 'פתוחה' },
  { value: 'closed', label: 'סגורה' },
]

export function CandidateApplicationsPage() {
  const [view, setView] = useState<DashboardView | null>(null)
  const [applications, setApplications] = useState<CandidateApplicationSummary[] | null>(null)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [pendingId, setPendingId] = useState<number | null>(null)
  const [statusFilter, setStatusFilter] = useState(ALL)
  const [jobStatusFilter, setJobStatusFilter] = useState(ALL)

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
      <AppShell mode="candidate" email={''} current={'applications'} onLogout={onLogout}>
        <p className="muted">טוען…</p>
      </AppShell>
    )
  }

  const byStatus = (row: CandidateApplicationSummary) => statusFilter === ALL || row.status === statusFilter
  const byJobStatus = (row: CandidateApplicationSummary) =>
    jobStatusFilter === ALL || row.job_status === jobStatusFilter
  const statusPool = applications.filter(byJobStatus)
  const jobStatusPool = applications.filter(byStatus)
  const visible = applications.filter((row) => byStatus(row) && byJobStatus(row))
  const filtering = statusFilter !== ALL || jobStatusFilter !== ALL

  function clearFilters() {
    setStatusFilter(ALL)
    setJobStatusFilter(ALL)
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
          <section className="filters" aria-label="סינון מועמדויות">
            <FilterChips
              label="סטטוס מועמדות"
              options={countOptions(statusPool, STATUS_OPTIONS, (row) => [row.status])}
              value={statusFilter}
              total={statusPool.length}
              onChange={setStatusFilter}
            />
            <FilterChips
              label="סטטוס משרה"
              options={countOptions(jobStatusPool, JOB_STATUS_OPTIONS, (row) => [row.job_status])}
              value={jobStatusFilter}
              total={jobStatusPool.length}
              onChange={setJobStatusFilter}
            />
            {filtering ? (
              <div className="filters-summary">
                <span className="muted">
                  מוצגות {visible.length} מתוך {applications.length} מועמדויות
                </span>
                <button type="button" className="text-button" onClick={clearFilters}>
                  ניקוי סינון
                </button>
              </div>
            ) : null}
          </section>
          {visible.length === 0 ? (
            <section className="empty-state">
              <h2>אין מועמדויות שמתאימות לסינון</h2>
              <button type="button" onClick={clearFilters}>
                ניקוי סינון
              </button>
            </section>
          ) : null}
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
                {visible.map((row) => (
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
            {visible.map((row) => (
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
