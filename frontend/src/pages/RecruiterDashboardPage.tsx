/**
 * Recruiter dashboard listing owned Jobs and their active-applicant counts.
 */

import { useEffect, useState } from 'react'
import {
  ApiError,
  getRecruiterDashboard,
  logoutAccount,
  type RecruiterDashboardView,
} from '../auth/authApi'
import { REGION_OPTIONS, TOPIC_OPTIONS, jobRegions, jobTopics } from '../jobs/jobFacets'
import { navigate } from '../navigation'
import { AppShell } from '../ui/AppShell'
import { FilterChips } from '../ui/FilterChips'
import { ALL, countOptions } from '../ui/filters'
import { hebrewDate, hebrewError } from '../ui/displayLabels'
import { StatusBadge } from '../ui/StatusBadge'

type DashboardJob = RecruiterDashboardView['jobs'][number]
type FilterKey = 'status' | 'region' | 'topic' | 'applicants'

const STATUS_OPTIONS = [
  { value: 'open', label: 'פתוחה' },
  { value: 'closed', label: 'סגורה' },
]
const APPLICANT_OPTIONS = [
  { value: 'with', label: 'יש מועמדים' },
  { value: 'without', label: 'ללא מועמדים' },
]

const jobStatus = (job: DashboardJob) => [job.status]
const jobApplicants = (job: DashboardJob) => [job.applicant_count > 0 ? 'with' : 'without']

export function RecruiterDashboardPage() {
  const [view, setView] = useState<RecruiterDashboardView | null>(null)
  const [error, setError] = useState('')
  const [search, setSearch] = useState('')
  const [filters, setFilters] = useState<Record<FilterKey, string>>({
    status: ALL,
    region: ALL,
    topic: ALL,
    applicants: ALL,
  })

  useEffect(() => {
    let cancelled = false
    getRecruiterDashboard()
      .then((dashboard) => {
        if (!cancelled) {
          setView(dashboard)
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
        setError(hebrewError(err, 'לא ניתן לטעון את לוח הבקרה.'))
      })
    return () => {
      cancelled = true
    }
  }, [])

  async function onLogout() {
    await logoutAccount().catch(() => undefined)
    navigate('/login')
  }

  if (error) {
    return (
      <main className="page-message">
        <p className="form-error" role="alert">{error}</p>
      </main>
    )
  }

  if (view === null) {
    return (
      <AppShell mode="recruiter" email={''} current={'dashboard'} onLogout={onLogout}>
        <p className="muted">טוען…</p>
      </AppShell>
    )
  }

  const { jobs, summary } = view
  const term = search.trim().toLowerCase()
  const facets: Record<FilterKey, (job: DashboardJob) => string[]> = {
    status: jobStatus,
    region: jobRegions,
    topic: jobTopics,
    applicants: jobApplicants,
  }
  // skip lets each chip group count against the other active filters only.
  const matches = (job: DashboardJob, skip?: FilterKey) =>
    (!term || `${job.title} ${job.location}`.toLowerCase().includes(term)) &&
    (Object.keys(facets) as FilterKey[]).every(
      (key) => key === skip || filters[key] === ALL || facets[key](job).includes(filters[key]),
    )
  const visibleJobs = jobs.filter((job) => matches(job))
  const filtering = term !== '' || Object.values(filters).some((value) => value !== ALL)
  const pool = (key: FilterKey) => jobs.filter((job) => matches(job, key))
  const setFilter = (key: FilterKey) => (value: string) =>
    setFilters((current) => ({ ...current, [key]: value }))

  function clearFilters() {
    setSearch('')
    setFilters({ status: ALL, region: ALL, topic: ALL, applicants: ALL })
  }

  function chips(key: FilterKey, label: string, options: { value: string; label: string }[]) {
    const items = pool(key)
    return (
      <FilterChips
        label={label}
        options={countOptions(items, options, facets[key])}
        value={filters[key]}
        total={items.length}
        onChange={setFilter(key)}
      />
    )
  }

  return (
    <AppShell mode="recruiter" email={view.email} current="dashboard" onLogout={onLogout}>
      <header className="page-header">
        <div>
          <h1>ניהול משרות</h1>
          <p>צור ונהל את המשרות שלך במקום אחד</p>
          <div className="page-stats">
            <div className="stat-tile">
              <span className="stat-value">{summary.open_jobs}</span>
              <span className="stat-label">משרות פתוחות</span>
            </div>
            <div className="stat-tile">
              <span className="stat-value">{summary.open_job_applicants}</span>
              <span className="stat-label">מועמדים פעילים במשרות פתוחות</span>
            </div>
          </div>
        </div>
      </header>

      {jobs.length === 0 ? (
        <section className="empty-state">
          <h2>אין משרות עדיין</h2>
          <p>כשתפרסמו משרה ראשונה, היא תופיע כאן לניהול ולמעקב.</p>
          <button type="button" onClick={() => navigate('/recruiter/jobs/new')}>
            יצירת משרה ראשונה
          </button>
        </section>
      ) : (
        <>
          <section className="filters" aria-label="סינון משרות">
            <div className="search-row">
              <input
                type="search"
                aria-label="חיפוש משרה לפי כותרת או מיקום"
                placeholder="חיפוש לפי כותרת או מיקום..."
                value={search}
                onChange={(event) => setSearch(event.target.value)}
              />
            </div>
            {chips('status', 'סטטוס', STATUS_OPTIONS)}
            {chips('region', 'אזור', REGION_OPTIONS)}
            {chips('topic', 'תחום', TOPIC_OPTIONS)}
            {chips('applicants', 'מועמדים', APPLICANT_OPTIONS)}
            {filtering ? (
              <div className="filters-summary">
                <span className="muted">
                  מוצגות {visibleJobs.length} מתוך {jobs.length} משרות
                </span>
                <button type="button" className="text-button" onClick={clearFilters}>
                  ניקוי סינון
                </button>
              </div>
            ) : null}
          </section>
          {visibleJobs.length === 0 ? (
            <section className="empty-state">
              <h2>אין משרות שמתאימות לסינון</h2>
              <button type="button" onClick={clearFilters}>
                ניקוי סינון
              </button>
            </section>
          ) : null}
          <div className="jobs-table-wrap">
            <table className="jobs-table">
              <thead>
                <tr>
                  <th>כותרת</th>
                  <th>מיקום</th>
                  <th>סטטוס</th>
                  <th>מועמדים פעילים</th>
                  <th>עודכן</th>
                  <th>פעולות</th>
                </tr>
              </thead>
              <tbody>
                {visibleJobs.map((job) => (
                  <tr key={job.id}>
                    <td>{job.title}</td>
                    <td>{job.location}</td>
                    <td>
                      <StatusBadge status={job.status} />
                    </td>
                    <td>{job.applicant_count}</td>
                    <td>{hebrewDate(job.updated_at)}</td>
                    <td>
                      <div className="table-actions job-table-actions">
                        <button
                          type="button"
                          className="secondary-button"
                          onClick={() => navigate(`/recruiter/jobs/${job.id}`)}
                        >
                          צפייה
                        </button>
                        <button
                          type="button"
                          onClick={() => navigate(`/recruiter/jobs/${job.id}/applicants`)}
                        >
                          צפייה במועמדים
                        </button>
                        <button
                          type="button"
                          className="secondary-button"
                          onClick={() => navigate(`/recruiter/jobs/${job.id}/edit`)}
                        >
                          עריכה
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <ul className="job-cards">
            {visibleJobs.map((job) => (
              <li key={job.id} className="job-card">
                <div className="job-card-top">
                  <h2>{job.title}</h2>
                  <StatusBadge status={job.status} />
                </div>
                <p>{job.location}</p>
                <p>מועמדים פעילים: {job.applicant_count}</p>
                <p className="muted">עודכן לאחרונה: {hebrewDate(job.updated_at)}</p>
                <div className="button-row">
                  <button type="button" className="secondary-button" onClick={() => navigate(`/recruiter/jobs/${job.id}`)}>
                    צפייה
                  </button>
                  <button type="button" onClick={() => navigate(`/recruiter/jobs/${job.id}/applicants`)}>
                    צפייה במועמדים
                  </button>
                  <button type="button" className="secondary-button" onClick={() => navigate(`/recruiter/jobs/${job.id}/edit`)}>
                    עריכה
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
