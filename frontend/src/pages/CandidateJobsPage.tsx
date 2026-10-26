/**
 * Candidate home: search and browse open Jobs.
 */

// ORIGINAL CODE BEFORE PARALLEL REQUEST OPTIMIZATION — Preserved for easy rollback if issues are discovered.
// import { useEffect, useState, type FormEvent } from 'react'
import { useEffect, useRef, useState, type FormEvent } from 'react'
import {
  ApiError,
  getCandidateDashboard,
  logoutAccount,
  type DashboardView,
} from '../auth/authApi'
import { searchOpenJobs, type CandidateJob } from '../jobs/candidateJobsApi'
import {
  REGION_OPTIONS,
  TOPIC_OPTIONS,
  WORK_MODEL_OPTIONS,
  jobRegions,
  jobTopics,
  jobWorkModels,
} from '../jobs/jobFacets'
import { navigate } from '../navigation'
import { AppShell } from '../ui/AppShell'
import { FilterChips } from '../ui/FilterChips'
import { ALL, countOptions } from '../ui/filters'
import { hebrewDate, hebrewError } from '../ui/displayLabels'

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
  const [region, setRegion] = useState(ALL)
  const [topic, setTopic] = useState(ALL)
  const [workModel, setWorkModel] = useState(ALL)
  const viewRef = useRef<DashboardView | null>(null)

  useEffect(() => {
    let cancelled = false
    getCandidateDashboard()
      .then((data) => {
        if (!cancelled) {
          viewRef.current = data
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
    // ORIGINAL CODE BEFORE PARALLEL REQUEST OPTIMIZATION — Preserved for easy rollback if issues are discovered.
    // if (view === null) {
    //   return
    // }
    let cancelled = false
    setPending(true)
    searchOpenJobs(submittedQuery)
      .then((results) => {
        // ORIGINAL CODE BEFORE PARALLEL REQUEST OPTIMIZATION — Preserved for easy rollback if issues are discovered.
        // if (!cancelled) {
        //   setJobs(results)
        //   setError('')
        // }
        if (cancelled) {
          return
        }
        setJobs(results)
        if (viewRef.current !== null) {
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
        // ORIGINAL CODE BEFORE PARALLEL REQUEST OPTIMIZATION — Preserved for easy rollback if issues are discovered.
        // setError(hebrewError(err, 'לא ניתן לטעון את המשרות.'))
        setError((current) =>
          viewRef.current === null && current
            ? current
            : hebrewError(err, 'לא ניתן לטעון את המשרות.'),
        )
      })
      .finally(() => {
        if (!cancelled) {
          setPending(false)
        }
      })
    return () => {
      cancelled = true
    }
  // ORIGINAL CODE BEFORE PARALLEL REQUEST OPTIMIZATION — Preserved for easy rollback if issues are discovered.
  // }, [view, submittedQuery])
  }, [submittedQuery])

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
      <AppShell mode="candidate" email={''} current={'jobs'} onLogout={onLogout}>
        <p className="muted">טוען…</p>
      </AppShell>
    )
  }

  const searching = submittedQuery.trim().length > 0
  const allJobs = jobs ?? []
  const matches = (job: CandidateJob, skip?: 'region' | 'topic' | 'work') =>
    (skip === 'region' || region === ALL || jobRegions(job).includes(region)) &&
    (skip === 'topic' || topic === ALL || jobTopics(job).includes(topic)) &&
    (skip === 'work' || workModel === ALL || jobWorkModels(job).includes(workModel))
  const visibleJobs = allJobs.filter((job) => matches(job))
  const filtering = region !== ALL || topic !== ALL || workModel !== ALL
  // Each group counts against the other active filters, so the numbers match what a click will show.
  const regionPool = allJobs.filter((job) => matches(job, 'region'))
  const topicPool = allJobs.filter((job) => matches(job, 'topic'))
  const workPool = allJobs.filter((job) => matches(job, 'work'))

  function clearFilters() {
    setRegion(ALL)
    setTopic(ALL)
    setWorkModel(ALL)
  }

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

      {allJobs.length > 0 ? (
        <section className="filters" aria-label="סינון משרות">
          <FilterChips
            label="אזור"
            options={countOptions(regionPool, REGION_OPTIONS, jobRegions)}
            value={region}
            total={regionPool.length}
            onChange={setRegion}
          />
          <FilterChips
            label="תחום"
            options={countOptions(topicPool, TOPIC_OPTIONS, jobTopics)}
            value={topic}
            total={topicPool.length}
            onChange={setTopic}
          />
          <FilterChips
            label="מודל עבודה"
            options={countOptions(workPool, WORK_MODEL_OPTIONS, jobWorkModels)}
            value={workModel}
            total={workPool.length}
            onChange={setWorkModel}
          />
          {filtering ? (
            <div className="filters-summary">
              <span className="muted">
                מוצגות {visibleJobs.length} מתוך {allJobs.length} משרות
              </span>
              <button type="button" className="text-button" onClick={clearFilters}>
                ניקוי סינון
              </button>
            </div>
          ) : null}
        </section>
      ) : null}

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
      ) : filtering && visibleJobs.length === 0 ? (
        <section className="empty-state">
          <h2>אין משרות שמתאימות לסינון</h2>
          <p>נסו להסיר חלק מהמסננים.</p>
          <button type="button" onClick={clearFilters}>
            ניקוי סינון
          </button>
        </section>
      ) : (
        <ul className="discovery-list">
          {visibleJobs.map((job) => (
            <li key={job.id} className="job-card">
              <h2>{job.title}</h2>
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
