/**
 * Candidate home: search and browse open Jobs.
 */

import { navigate } from '../../controller/navigateToPath.controller'
import { useCandidateJobsController } from '../../controller/pages/CandidateJobSearchPage.controller'
import { AppShell } from '../components/SidebarLayout.view'
import { FilterChips } from '../components/FilterChips.view'
import { hebrewDate } from '../hebrewLabels.view'

function preview(text: string) {
  const compact = text.replace(/\s+/g, ' ').trim()
  if (compact.length <= 140) {
    return compact
  }
  return `${compact.slice(0, 137)}…`
}

export function CandidateJobsPage() {
  const {
    view,
    query,
    setQuery,
    jobs,
    error,
    pending,
    region,
    setRegion,
    topic,
    setTopic,
    workModel,
    setWorkModel,
    onLogout,
    onSearch,
    searching,
    allJobs,
    visibleJobs,
    filtering,
    regionPool,
    topicPool,
    workPool,
    regionOptions,
    topicOptions,
    workModelOptions,
    clearFilters,
  } = useCandidateJobsController()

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
            options={regionOptions}
            value={region}
            total={regionPool.length}
            onChange={setRegion}
          />
          <FilterChips
            label="תחום"
            options={topicOptions}
            value={topic}
            total={topicPool.length}
            onChange={setTopic}
          />
          <FilterChips
            label="מודל עבודה"
            options={workModelOptions}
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
