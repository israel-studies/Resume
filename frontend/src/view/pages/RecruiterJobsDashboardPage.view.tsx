/**
 * Recruiter dashboard listing owned Jobs and their active-applicant counts.
 */

import { REGION_OPTIONS, TOPIC_OPTIONS } from '../../model/jobs/jobFilterCategories.model'
import { navigate } from '../../controller/navigateToPath.controller'
import {
  APPLICANT_OPTIONS,
  STATUS_OPTIONS,
  useRecruiterDashboardController,
  type FilterKey,
} from '../../controller/pages/RecruiterJobsDashboardPage.controller'
import { AppShell } from '../components/SidebarLayout.view'
import { FilterChips } from '../components/FilterChips.view'
import { hebrewDate } from '../hebrewLabels.view'
import { StatusBadge } from '../components/JobStatusBadge.view'

export function RecruiterDashboardPage() {
  const {
    view,
    error,
    search,
    setSearch,
    filters,
    jobs,
    visibleJobs,
    filtering,
    pool,
    setFilter,
    countFacetOptions,
    clearFilters,
    onLogout,
  } = useRecruiterDashboardController()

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

  const { summary } = view

  function chips(key: FilterKey, label: string, options: { value: string; label: string }[]) {
    const items = pool(key)
    return (
      <FilterChips
        label={label}
        options={countFacetOptions(items, key, options)}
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
