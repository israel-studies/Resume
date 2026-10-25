/**
 * Candidate details view for one open Job, including apply and snapshot update.
 */

import { useEffect, useState } from 'react'
import {
  getJobApplication,
  submitJobApplication,
  updateJobApplicationCv,
  withdrawApplication,
  type CandidateApplication,
} from '../applications/candidateApplicationsApi'
import { ApiError, getCandidateDashboard, logoutAccount } from '../auth/authApi'
import { getCurrentCv, type CandidateCv } from '../cvs/candidateCvApi'
import { getOpenJob, type CandidateJob } from '../jobs/candidateJobsApi'
import { navigate } from '../navigation'
import { AppShell } from '../ui/AppShell'
import { ExpandableText } from '../ui/ExpandableText'
import {
  hebrewApplicationStatus,
  hebrewDate,
  hebrewError,
  hebrewGithubAnalysisStatus,
} from '../ui/displayLabels'
import { StatusBadge } from '../ui/StatusBadge'

type CandidateJobDetailPageProps = {
  jobId: number
}

export function CandidateJobDetailPage({ jobId }: CandidateJobDetailPageProps) {
  const [email, setEmail] = useState('')
  const [job, setJob] = useState<CandidateJob | null>(null)
  const [application, setApplication] = useState<CandidateApplication | null>(null)
  const [cv, setCv] = useState<CandidateCv | null>(null)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [pending, setPending] = useState(false)

  useEffect(() => {
    let cancelled = false
    Promise.all([
      getCandidateDashboard(),
      getOpenJob(jobId),
      getJobApplication(jobId),
      getCurrentCv(),
    ])
      .then(([dashboard, jobData, currentApplication, currentCv]) => {
        if (cancelled) {
          return
        }
        setEmail(dashboard.email)
        setJob(jobData)
        setApplication(currentApplication)
        setCv(currentCv)
      })
      .catch((err) => {
        if (cancelled) {
          return
        }
        if (err instanceof ApiError && (err.status === 401 || err.status === 403)) {
          navigate('/login')
          return
        }
        setError(hebrewError(err, 'המשרה אינה זמינה.'))
      })
    return () => {
      cancelled = true
    }
  }, [jobId])

  async function onLogout() {
    await logoutAccount().catch(() => undefined)
    navigate('/login')
  }

  async function onApply() {
    setError('')
    setNotice('')
    setPending(true)
    try {
      const submitted = await submitJobApplication(jobId)
      setApplication(submitted)
      setNotice(application?.status === 'withdrawn' ? 'המועמדות הוגשה מחדש.' : 'המועמדות הוגשה.')
    } catch (err) {
      setError(hebrewError(err, 'לא ניתן להגיש מועמדות.'))
    } finally {
      setPending(false)
    }
  }

  async function onWithdraw() {
    if (application === null) {
      return
    }
    if (!window.confirm('לבטל את המועמדות למשרה זו? המועמדות תישמר בהיסטוריה.')) {
      return
    }
    setError('')
    setNotice('')
    setPending(true)
    try {
      const withdrawn = await withdrawApplication(application.id)
      setApplication(withdrawn)
      setNotice('המועמדות בוטלה.')
    } catch (err) {
      setError(hebrewError(err, 'לא ניתן לבטל את המועמדות.'))
    } finally {
      setPending(false)
    }
  }

  async function onUpdateSnapshot() {
    if (!window.confirm('לעדכן את קורות החיים במועמדות לפי קורות החיים הנוכחיים?')) {
      return
    }
    setError('')
    setNotice('')
    setPending(true)
    try {
      const updated = await updateJobApplicationCv(jobId)
      setApplication(updated)
      setNotice('קורות החיים במועמדות עודכנו.')
    } catch (err) {
      setError(hebrewError(err, 'לא ניתן לעדכן את קורות החיים במועמדות.'))
    } finally {
      setPending(false)
    }
  }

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

  const canUpdateSnapshot =
    application !== null && application.status === 'submitted' && job.status === 'open'
  const canWithdraw = application !== null && application.status === 'submitted'
  const canResubmit =
    application !== null && application.status === 'withdrawn' && job.status === 'open'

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
