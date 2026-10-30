/**
 * Candidate details view for one open Job, including apply and snapshot update.
 */

import { navigate } from '../../controller/navigateToPath.controller'
import { useCandidateJobDetailController } from '../../controller/pages/CandidateJobDetailAndApplyPage.controller'
import { AppShell } from '../components/SidebarLayout.view'
import { ExpandableText } from '../components/ExpandableTextPreview.view'
import {
  hebrewApplicationStatus,
  hebrewDate,
  hebrewGithubAnalysisStatus,
} from '../hebrewLabels.view'
import { StatusBadge } from '../components/JobStatusBadge.view'

type CandidateJobDetailPageProps = {
  jobId: number
}

export function CandidateJobDetailPage({ jobId }: CandidateJobDetailPageProps) {
  const {
    email,
    job,
    application,
    cv,
    error,
    notice,
    pending,
    canUpdateSnapshot,
    canWithdraw,
    canResubmit,
    onApply,
    onWithdraw,
    onUpdateSnapshot,
    onLogout,
  } = useCandidateJobDetailController(jobId)

  if (error && job === null) {
    return (
      <main className="page-message">
        <p className="form-error" role="alert">{error}</p>
        <button type="button" className="secondary-button" onClick={() => navigate('/candidate')}>
          חזרה לחיפוש
        </button>
      </main>
    )
  }

  if (job === null) {
    return (
      <AppShell mode="candidate" email={email} current={'jobs'} onLogout={onLogout}>
        <p className="muted">טוען…</p>
      </AppShell>
    )
  }

  return (
    <AppShell mode="candidate" email={email} current="jobs" onLogout={onLogout}>
      <header className="page-header">
        <div>
          <StatusBadge status={job.status} />
          <h1>{job.title}</h1>
          <p>
            מיקום: {job.location}
            {hebrewDate(job.updated_at) ? ` · עודכן לאחרונה: ${hebrewDate(job.updated_at)}` : ''}
          </p>
        </div>
        <button type="button" className="secondary-button" onClick={() => navigate('/candidate')}>
          חזרה לחיפוש
        </button>
      </header>
      {error ? <p className="form-error" role="alert">{error}</p> : null}
      {notice ? <p className="form-success" role="status">{notice}</p> : null}
      <section className="content-card">
        <h2>תיאור המשרה</h2>
        <ExpandableText text={job.description} />
        <h2>דרישות התפקיד</h2>
        <ExpandableText text={job.requirements} />
      </section>
      <section className="content-card">
        <h2>מועמדות</h2>
        {application ? (
          <>
            <p>הוגשה מועמדות · סטטוס: {hebrewApplicationStatus(application.status)}</p>
            <p className="muted">
              הוגשה: {hebrewDate(application.created_at)}
              {hebrewDate(application.submitted_cv_updated_at)
                ? ` · קורות החיים במועמדות עודכנו: ${hebrewDate(application.submitted_cv_updated_at)}`
                : ''}
            </p>
            <p>
              מקור קורות החיים במועמדות:{' '}
              {application.submitted_cv_source === 'file' ? 'קובץ' : 'טקסט'}
              {application.submitted_cv_original_filename
                ? ` · ${application.submitted_cv_original_filename}`
                : ''}
            </p>
            <ExpandableText text={application.submitted_cv_text} />
            <p>
              {hebrewGithubAnalysisStatus(
                application.github_analysis_consent,
                application.github_profile_url,
              )}
            </p>
            {canUpdateSnapshot || canWithdraw || canResubmit ? (
              <div className="button-row">
                {canUpdateSnapshot ? (
                  <button type="button" onClick={onUpdateSnapshot} disabled={pending}>
                    עדכון קורות החיים במועמדות
                  </button>
                ) : null}
                {canWithdraw ? (
                  <button type="button" className="danger-button" onClick={onWithdraw} disabled={pending}>
                    ביטול מועמדות
                  </button>
                ) : null}
                {canResubmit && cv ? (
                  <button type="button" onClick={onApply} disabled={pending}>
                    הגשת מועמדות מחדש
                  </button>
                ) : null}
              </div>
            ) : application.status === 'withdrawn' && !cv ? (
              <>
                <p>יש לשמור קורות חיים לפני הגשת מועמדות מחדש.</p>
                <div className="button-row">
                  <button type="button" className="secondary-button" onClick={() => navigate('/candidate/cv')}>
                    מעבר לקורות החיים שלי
                  </button>
                </div>
              </>
            ) : application.status === 'submitted' ? (
              <p className="muted">לא ניתן לעדכן את קורות החיים במועמדות זו.</p>
            ) : null}
          </>
        ) : cv ? (
          <>
            <p>ניתן להגיש מועמדות עם קורות החיים הנוכחיים.</p>
            <div className="button-row">
              <button type="button" onClick={onApply} disabled={pending}>
                הגשת מועמדות
              </button>
            </div>
          </>
        ) : (
          <>
            <p>יש לשמור קורות חיים לפני הגשת מועמדות.</p>
            <div className="button-row">
              <button type="button" className="secondary-button" onClick={() => navigate('/candidate/cv')}>
                מעבר לקורות החיים שלי
              </button>
            </div>
          </>
        )}
      </section>
    </AppShell>
  )
}
