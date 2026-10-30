/**
 * Candidate list of owned Applications, including closed Jobs and withdrawn rows.
 */

import type { CandidateApplicationSummary } from '../../model/applications/candidateApplicationsApi.model'
import { navigate } from '../../controller/navigateToPath.controller'
import { useCandidateApplicationsController } from '../../controller/pages/CandidateMyApplicationsPage.controller'
import { AppShell } from '../components/SidebarLayout.view'
import { FilterChips } from '../components/FilterChips.view'
import { hebrewApplicationStatus, hebrewDate } from '../hebrewLabels.view'
import { StatusBadge } from '../components/JobStatusBadge.view'

export function CandidateApplicationsPage() {
  const {
    view,
    applications,
    error,
    notice,
    pendingId,
    statusFilter,
    setStatusFilter,
    jobStatusFilter,
    setJobStatusFilter,
    statusPool,
    jobStatusPool,
    statusOptions,
    jobStatusOptions,
    visible,
    filtering,
    clearFilters,
    onWithdraw,
    onResubmit,
    onLogout,
  } = useCandidateApplicationsController()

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
              options={statusOptions}
              value={statusFilter}
              total={statusPool.length}
              onChange={setStatusFilter}
            />
            <FilterChips
              label="סטטוס משרה"
              options={jobStatusOptions}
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
