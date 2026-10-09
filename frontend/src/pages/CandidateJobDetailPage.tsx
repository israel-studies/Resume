/**
 * Candidate details view for one open Job, without Recruiter management actions.
 */

import { useEffect, useState } from 'react'
import { ApiError, getCandidateDashboard, logoutAccount } from '../auth/authApi'
import { getOpenJob, type CandidateJob } from '../jobs/candidateJobsApi'
import { navigate } from '../navigation'
import { AppShell } from '../ui/AppShell'
import { hebrewDate, hebrewError } from '../ui/displayLabels'
import { StatusBadge } from '../ui/StatusBadge'

type CandidateJobDetailPageProps = {
  jobId: number
}

export function CandidateJobDetailPage({ jobId }: CandidateJobDetailPageProps) {
  const [email, setEmail] = useState('')
  const [job, setJob] = useState<CandidateJob | null>(null)
  const [error, setError] = useState('')

  useEffect(() => {
    let cancelled = false
    getCandidateDashboard()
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

    getOpenJob(jobId)
      .then((data) => {
        if (!cancelled) {
          setJob(data)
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
      <main className="page-message">
        <p>טוען…</p>
      </main>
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
      <section className="content-card">
        <h2>תיאור המשרה</h2>
        <p className="body-copy">{job.description}</p>
        <h2>דרישות התפקיד</h2>
        <p className="body-copy">{job.requirements}</p>
      </section>
    </AppShell>
  )
}
