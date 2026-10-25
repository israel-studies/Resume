/**
 * Recruiter form for creating or editing an owned Job posting.
 */

import { useEffect, useState, type FormEvent } from 'react'
import { ApiError, getRecruiterDashboard, logoutAccount } from '../auth/authApi'
import {
  createJob,
  getOwnedJob,
  updateJob,
  type JobFields,
} from '../jobs/jobsApi'
import { navigate } from '../navigation'
import { AppShell } from '../ui/AppShell'
import { hebrewError } from '../ui/displayLabels'

type RecruiterJobFormPageProps = {
  jobId?: number
}

const emptyFields: JobFields = {
  title: '',
  description: '',
  requirements: '',
  location: '',
}

export function RecruiterJobFormPage({ jobId }: RecruiterJobFormPageProps) {
  const isEdit = jobId !== undefined
  const [email, setEmail] = useState('')
  const [fields, setFields] = useState<JobFields>(emptyFields)
  const [error, setError] = useState('')
  const [pending, setPending] = useState(false)
  const [loading, setLoading] = useState(true)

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

    if (jobId === undefined) {
      setLoading(false)
      return () => {
        cancelled = true
      }
    }

    getOwnedJob(jobId)
      .then((job) => {
        if (!cancelled) {
          setFields({
            title: job.title,
            description: job.description,
            requirements: job.requirements,
            location: job.location,
          })
          setLoading(false)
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
        setLoading(false)
      })
    return () => {
      cancelled = true
    }
  }, [jobId])

  async function onSubmit(event: FormEvent) {
    event.preventDefault()
    setError('')
    setPending(true)
    try {
      const job = isEdit && jobId !== undefined
        ? await updateJob(jobId, fields)
        : await createJob(fields)
      navigate(`/recruiter/jobs/${job.id}`)
    } catch (err) {
      setError(hebrewError(err, 'לא ניתן לשמור את המשרה.'))
    } finally {
      setPending(false)
    }
  }

  async function onLogout() {
    await logoutAccount().catch(() => undefined)
    navigate('/login')
  }

  if (loading) {
    return (
      <AppShell mode="recruiter" email={email} current={isEdit ? 'jobs' : 'job-create'} onLogout={onLogout}>
        <p className="muted">טוען…</p>
      </AppShell>
    )
  }

  return (
    <AppShell
      mode="recruiter"
      email={email}
      current={isEdit ? 'jobs' : 'job-create'}
      onLogout={onLogout}
    >
      <header className="page-header">
        <div>
          <h1>{isEdit ? 'עריכת משרה' : 'יצירת משרה'}</h1>
          <p>
            {isEdit
              ? 'עדכנו את פרטי המשרה. הסטטוס משתנה ממסך הצפייה.'
              : 'מלאו את פרטי המשרה. הסטטוס ההתחלתי יהיה פתוחה.'}
          </p>
        </div>
      </header>
      <section className="content-card">
        <form onSubmit={onSubmit}>
          <label htmlFor="job-title">כותרת המשרה</label>
          <input
            id="job-title"
            name="title"
            required
            value={fields.title}
            onChange={(event) => setFields({ ...fields, title: event.target.value })}
          />
          <label htmlFor="job-location">מיקום</label>
          <input
            id="job-location"
            name="location"
            required
            value={fields.location}
            onChange={(event) => setFields({ ...fields, location: event.target.value })}
          />
          <label htmlFor="job-description">תיאור המשרה</label>
          <textarea
            id="job-description"
            name="description"
            required
            rows={5}
            value={fields.description}
            onChange={(event) => setFields({ ...fields, description: event.target.value })}
          />
          <label htmlFor="job-requirements">דרישות התפקיד</label>
          <textarea
            id="job-requirements"
            name="requirements"
            required
            rows={5}
            value={fields.requirements}
            onChange={(event) => setFields({ ...fields, requirements: event.target.value })}
          />
          {error ? <p className="form-error" role="alert">{error}</p> : null}
          <div className="button-row">
            <button type="submit" disabled={pending}>
              {pending ? 'שומר…' : isEdit ? 'שמירה' : 'יצירת משרה'}
            </button>
            <button type="button" className="secondary-button" onClick={() => navigate('/recruiter')}>
              ביטול
            </button>
          </div>
        </form>
      </section>
    </AppShell>
  )
}
