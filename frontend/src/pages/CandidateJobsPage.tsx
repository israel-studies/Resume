/**
 * Candidate home: search and browse open Jobs.
 */

import { useEffect, useState, type FormEvent } from 'react'
import {
  ApiError,
  getCandidateDashboard,
  logoutAccount,
  type DashboardView,
} from '../auth/authApi'
import { searchOpenJobs, type CandidateJob } from '../jobs/candidateJobsApi'
import { navigate } from '../navigation'
import { AppShell } from '../ui/AppShell'
import { hebrewDate, hebrewError } from '../ui/displayLabels'
import { StatusBadge } from '../ui/StatusBadge'

function preview(text: string) {
  const compact = text.replace(/\s+/g, ' ').trim()
  if (compact.length <= 140) {
    return compact
  }
  return `${compact.slice(0, 137)}…`
}

export function CandidateJobsPage() {
  const [view, setView] = useState<DashboardView | null>(null)
  const [query, setQuery] = useState('')
  const [submittedQuery, setSubmittedQuery] = useState('')
  const [jobs, setJobs] = useState<CandidateJob[] | null>(null)
  const [error, setError] = useState('')
  const [pending, setPending] = useState(false)

  useEffect(() => {
    let cancelled = false
    getCandidateDashboard()
      .then((data) => {
        if (!cancelled) {
          setView(data)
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
        setError(hebrewError(err, 'לא ניתן לטעון את אזור המועמד.'))
      })
    return () => {
      cancelled = true
    }
  }, [])

  useEffect(() => {
    if (view === null) {
      return
    }
    let cancelled = false
    setPending(true)
    searchOpenJobs(submittedQuery)
      .then((results) => {
        if (!cancelled) {
          setJobs(results)
          setError('')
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
        setError(hebrewError(err, 'לא ניתן לטעון את המשרות.'))
      })
      .finally(() => {
        if (!cancelled) {
          setPending(false)
        }
      })
    return () => {
      cancelled = true
    }
  }, [view, submittedQuery])

  async function onLogout() {
    await logoutAccount().catch(() => undefined)
    navigate('/login')
  }

  function onSearch(event: FormEvent) {
    event.preventDefault()
    setSubmittedQuery(query)
  }

  if (view === null && error) {
    return (
      <main className="page-message">
        <p className="form-error" role="alert">{error}</p>
      </main>
    )
  }

  if (view === null) {
    return (
      <main className="page-message">
        <p>טוען…</p>
      </main>
    )
  }

  const searching = submittedQuery.trim().length > 0

  return (
    <AppShell mode="candidate" email={view.email} current="jobs" onLogout={onLogout}>
      <header className="page-header">
        <div>
          <h1>חיפוש משרות</h1>
          <p>מצאו משרות פתוחות לפי תפקיד, מיקום או דרישות.</p>
        </div>
      </header>

      <form className="search-form" onSubmit={onSearch} role="search">
        <label htmlFor="job-search">חיפוש משרות</label>
        <div className="search-row">
          <input
            id="job-search"
            name="q"
            type="search"
            placeholder="חיפוש לפי תפקיד, מיקום או דרישות..."
            value={query}
            onChange={(event) => setQuery(event.target.value)}
          />
          <button type="submit" disabled={pending}>
            חיפוש
          </button>
        </div>
      </form>

      {error ? <p className="form-error" role="alert">{error}</p> : null}

      {jobs === null && pending ? (
        <p>טוען משרות…</p>
      ) : jobs !== null && jobs.length === 0 ? (
        <section className="empty-state">
          <h2>{searching ? 'לא נמצאו משרות מתאימות' : 'אין משרות פתוחות כרגע'}</h2>
          <p>
            {searching
              ? 'נסו ניסוח אחר, או נקו את החיפוש כדי לראות את כל המשרות הפתוחות.'
              : 'כשמגייסים יפרסמו משרות פתוחות, הן יופיעו כאן.'}
          </p>
        </section>
      ) : (
        <ul className="discovery-list">
          {(jobs ?? []).map((job) => (
            <li key={job.id} className="job-card">
              <div className="job-card-top">
                <h2>{job.title}</h2>
                <StatusBadge status={job.status} />
              </div>
              <p>{job.location}</p>
              <p className="muted">{preview(job.description || job.requirements)}</p>
              {hebrewDate(job.updated_at) ? (
                <p className="muted">עודכן לאחרונה: {hebrewDate(job.updated_at)}</p>
              ) : null}
              <div className="button-row">
                <button
                  type="button"
                  className="secondary-button"
                  onClick={() => navigate(`/candidate/jobs/${job.id}`)}
                >
                  צפייה במשרה
                </button>
              </div>
            </li>
          ))}
        </ul>
      )}
    </AppShell>
  )
}
