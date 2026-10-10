/**
 * Recruiter details for one owned-Job Application and its submitted CV snapshot.
 */

import { useEffect, useState } from 'react'
import {
  getApplicationCvFileUrl,
  getRecruiterApplication,
  type RecruiterApplicationDetail,
} from '../applications/recruiterApplicationsApi'
import { ApiError, getRecruiterDashboard, logoutAccount } from '../auth/authApi'
import { navigate } from '../navigation'
import { AppShell } from '../ui/AppShell'
import { hebrewDate, hebrewError, hebrewRecruiterApplicationStatus } from '../ui/displayLabels'
import { StatusBadge } from '../ui/StatusBadge'

type RecruiterApplicationDetailPageProps = {
  applicationId: number
}

export function RecruiterApplicationDetailPage({
  applicationId,
}: RecruiterApplicationDetailPageProps) {
  const [email, setEmail] = useState('')
  const [application, setApplication] = useState<RecruiterApplicationDetail | null>(null)
  const [error, setError] = useState('')
  const [pending, setPending] = useState(false)

  useEffect(() => {
    let cancelled = false
    Promise.all([getRecruiterDashboard(), getRecruiterApplication(applicationId)])
      .then(([dashboard, detail]) => {
        if (cancelled) {
          return
        }
        setEmail(dashboard.email)
        setApplication(detail)
      })
      .catch((err) => {
        if (cancelled) {
          return
        }
        if (err instanceof ApiError && (err.status === 401 || err.status === 403 || err.status === 404)) {
          navigate('/recruiter')
          return
        }
        setError(hebrewError(err, 'לא ניתן לטעון את פרטי המועמד.'))
      })
    return () => {
      cancelled = true
    }
  }, [applicationId])

  async function onLogout() {
    await logoutAccount().catch(() => undefined)
    navigate('/login')
  }

  async function onOpenFile() {
    setError('')
    setPending(true)
    try {
      const access = await getApplicationCvFileUrl(applicationId)
      window.open(access.url, '_blank', 'noopener,noreferrer')
    } catch (err) {
      setError(hebrewError(err, 'לא ניתן לפתוח את קובץ קורות החיים.'))
    } finally {
      setPending(false)
    }
  }

  if (error && application === null) {
    return (
      <main className="page-message">
        <p className="form-error" role="alert">{error}</p>
      </main>
    )
  }

  if (application === null) {
    return (
      <main className="page-message">
        <p>טוען…</p>
      </main>
    )
  }

  const withdrawn = application.status === 'withdrawn'

  return (
    <AppShell mode="recruiter" email={email} current="jobs" onLogout={onLogout}>
      <header className="page-header">
        <div>
          <StatusBadge status={application.job_status} />
          <h1>{application.job_title}</h1>
          <p>
            מועמד: <span dir="ltr">{application.candidate_email}</span>
            {` · ${hebrewRecruiterApplicationStatus(application.status)}`}
          </p>
        </div>
        <button
          type="button"
          className="secondary-button"
          onClick={() => navigate(`/recruiter/jobs/${application.job_id}/applicants`)}
        >
          חזרה למועמדים
        </button>
      </header>
      {error ? <p className="form-error" role="alert">{error}</p> : null}
      <section className={withdrawn ? 'content-card is-inactive' : 'content-card'}>
        <h2>פרטי המועמדות</h2>
        <p>אימייל: <span dir="ltr">{application.candidate_email}</span></p>
        <p>סטטוס: {hebrewRecruiterApplicationStatus(application.status)}</p>
        <p className="muted">
          הוגשה: {hebrewDate(application.created_at)}
          {hebrewDate(application.submitted_cv_updated_at)
            ? ` · קורות החיים במועמדות עודכנו: ${hebrewDate(application.submitted_cv_updated_at)}`
            : ''}
        </p>
        <p>משרה: {application.job_title} · {application.job_location}</p>
      </section>
      {withdrawn ? (
        <section className="content-card is-inactive">
          <h2>קורות החיים</h2>
          <p>המועמד הסיר את מועמדותו. אין גישה לתוכן קורות החיים שהוגשו.</p>
        </section>
      ) : (
        <section className="content-card">
          <h2>קורות החיים שהוגשו</h2>
          <p>
            מקור: {application.submitted_cv_source === 'file' ? 'קובץ' : 'טקסט'}
            {application.submitted_cv_original_filename
              ? ` · ${application.submitted_cv_original_filename}`
              : ''}
          </p>
          <p className="body-copy">{application.submitted_cv_text}</p>
          {application.has_file ? (
            <div className="button-row">
              <button type="button" onClick={onOpenFile} disabled={pending}>
                פתיחת קובץ קורות החיים
              </button>
            </div>
          ) : null}
        </section>
      )}
    </AppShell>
  )
}
