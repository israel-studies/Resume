/**
 * Recruiter detail view for one owned Job, including close and reopen.
 */

import { useEffect, useState } from 'react'
import { ApiError, getRecruiterDashboard, logoutAccount } from '../auth/authApi'
import { closeJob, getOwnedJob, reopenJob, type Job } from '../jobs/jobsApi'
import { navigate } from '../navigation'
import { AppShell } from '../ui/AppShell'
import { ExpandableText } from '../ui/ExpandableText'
import { hebrewDate, hebrewError } from '../ui/displayLabels'
import { StatusBadge } from '../ui/StatusBadge'

type RecruiterJobDetailPageProps = {
  jobId: number
}

export function RecruiterJobDetailPage({ jobId }: RecruiterJobDetailPageProps) {
  const [email, setEmail] = useState('')
  const [job, setJob] = useState<Job | null>(null)
  const [error, setError] = useState('')
  const [pending, setPending] = useState(false)

  useEffect(() => {
    let cancelled = false
    getRecruiterDashboard()
      .then((dashboard) => {
        if (!cancelled) {
          setEmail(dashboard.email)
        }
      })
      .catch((err) => {
        if (cancelled) {
          return
        }
        if (err instanceof ApiError && (err.status === 401 || err.status === 403)) {
          navigate('/login')
        }
      })

    getOwnedJob(jobId)
      .then((data) => {
        if (!cancelled) {
          setJob(data)
        }
      })
      .catch((err) => {
        if (cancelled) {
          return
        }
        if (err instanceof ApiError && (err.status === 401 || err.status === 403 || err.status === 404)) {
          navigate('/recruiter')
          return
        }
        setError(hebrewError(err, 'לא ניתן לטעון את המשרה.'))
      })
    return () => {
      cancelled = true
    }
  }, [jobId])

  async function onToggleStatus() {
    if (job === null) {
      return
    }
    setError('')
    setPending(true)
    try {
      const updated = job.status === 'open' ? await closeJob(job.id) : await reopenJob(job.id)
      setJob(updated)
    } catch (err) {
      setError(hebrewError(err, 'לא ניתן לעדכן את סטטוס המשרה.'))
    } finally {
      setPending(false)
    }
  }

  async function onLogout() {
    await logoutAccount().catch(() => undefined)
    navigate('/login')
  }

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
