/**
 * Recruiter detail view for one owned Job, including close and reopen.
 */

import { navigate } from '../../controller/navigateToPath.controller'
import { useRecruiterJobDetailController } from '../../controller/pages/RecruiterJobDetailPage.controller'
import { AppShell } from '../components/SidebarLayout.view'
import { ExpandableText } from '../components/ExpandableTextPreview.view'
import { hebrewDate } from '../hebrewLabels.view'
import { StatusBadge } from '../components/JobStatusBadge.view'

type RecruiterJobDetailPageProps = {
  jobId: number
}

export function RecruiterJobDetailPage({ jobId }: RecruiterJobDetailPageProps) {
  const { email, job, error, pending, onToggleStatus, onLogout } = useRecruiterJobDetailController(jobId)

  if (error && job === null) {
    return (
      <main className="page-message">
        <p className="form-error" role="alert">{error}</p>
      </main>
    )
  }

  if (job === null) {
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
          <h1>{job.title}</h1>
          <p>
            מיקום: {job.location}
            {hebrewDate(job.updated_at) ? ` · עודכן לאחרונה: ${hebrewDate(job.updated_at)}` : ''}
          </p>
        </div>
        <div className="button-row">
          <button type="button" onClick={() => navigate(`/recruiter/jobs/${job.id}/applicants`)}>
            צפייה במועמדים
          </button>
          <button type="button" className="secondary-button" onClick={() => navigate(`/recruiter/jobs/${job.id}/edit`)}>
            עריכת משרה
          </button>
          <button
            type="button"
            className={job.status === 'open' ? 'danger-button' : 'secondary-button'}
            onClick={onToggleStatus}
            disabled={pending}
          >
            {job.status === 'open' ? 'סגירת משרה' : 'פתיחת המשרה מחדש'}
          </button>
        </div>
      </header>
      {error ? <p className="form-error" role="alert">{error}</p> : null}
      <section className="content-card">
        <h2>תיאור המשרה</h2>
        <ExpandableText text={job.description} />
        <h2>דרישות התפקיד</h2>
        <ExpandableText text={job.requirements} />
      </section>
    </AppShell>
  )
}
