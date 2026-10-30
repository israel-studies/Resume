/**
 * Recruiter applicants list for one owned Job, including withdrawn historical rows.
 */

import { navigate } from '../../controller/navigateToPath.controller'
import { useRecruiterApplicantsController } from '../../controller/pages/RecruiterJobApplicantsPage.controller'
import { AppShell } from '../components/SidebarLayout.view'
import { hebrewDate, hebrewRecruiterApplicationStatus } from '../hebrewLabels.view'
import { StatusBadge } from '../components/JobStatusBadge.view'

type RecruiterApplicantsPageProps = {
  jobId: number
}

export function RecruiterApplicantsPage({ jobId }: RecruiterApplicantsPageProps) {
  const { email, job, applications, error, onLogout } = useRecruiterApplicantsController(jobId)

  if (error && job === null) {
    return (
      <main className="page-message">
        <p className="form-error" role="alert">{error}</p>
      </main>
    )
  }

  if (job === null || applications === null) {
    return (
      <AppShell mode="recruiter" email={email} current={'jobs'} onLogout={onLogout}>
        <p className="muted">טוען…</p>
      </AppShell>
    )
  }

  return (
    <AppShell mode="recruiter" email={email} current="jobs" onLogout={onLogout}>
      <header className="page-header">
        <div>
          <StatusBadge status={job.status} />
          <h1>מועמדים ל{job.title}</h1>
          <p>מיקום: {job.location}</p>
        </div>
        <button type="button" className="secondary-button" onClick={() => navigate(`/recruiter/jobs/${job.id}`)}>
          חזרה למשרה
        </button>
      </header>
      {error ? <p className="form-error" role="alert">{error}</p> : null}
      {applications.length === 0 ? (
        <section className="empty-state">
          <h2>עדיין לא הוגשו מועמדויות למשרה זו</h2>
          <p>כשמועמדים יגישו מועמדות, הם יופיעו כאן לצפייה.</p>
        </section>
      ) : (
        <>
          <div className="jobs-table-wrap">
            <table className="jobs-table">
              <thead>
                <tr>
                  <th>אימייל</th>
                  <th>סטטוס</th>
                  <th>הוגשה</th>
                  <th>קורות חיים</th>
                  <th>פעולות</th>
                </tr>
              </thead>
              <tbody>
                {applications.map((row) => (
                  <tr key={row.id} className={row.status === 'withdrawn' ? 'is-inactive' : undefined}>
                    <td dir="ltr">{row.candidate_email}</td>
                    <td>{hebrewRecruiterApplicationStatus(row.status)}</td>
                    <td>{hebrewDate(row.created_at)}</td>
                    <td>
                      {row.status === 'withdrawn'
                        ? 'אין גישה לקורות החיים'
                        : row.submitted_cv_source === 'file'
                          ? row.submitted_cv_original_filename || 'קובץ'
                          : 'טקסט'}
                    </td>
                    <td>
                      <button
                        type="button"
                        className="text-button"
                        onClick={() => navigate(`/recruiter/applications/${row.id}`)}
                      >
                        צפייה בפרטי המועמד
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <ul className="job-cards">
            {applications.map((row) => (
              <li
                key={row.id}
                className={row.status === 'withdrawn' ? 'job-card is-inactive' : 'job-card'}
              >
                <div className="job-card-top">
                  <h2 dir="ltr">{row.candidate_email}</h2>
                </div>
                <p>{hebrewRecruiterApplicationStatus(row.status)}</p>
                <p className="muted">הוגשה: {hebrewDate(row.created_at)}</p>
                <div className="button-row">
                  <button
                    type="button"
                    className="secondary-button"
                    onClick={() => navigate(`/recruiter/applications/${row.id}`)}
                  >
                    צפייה בפרטי המועמד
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
