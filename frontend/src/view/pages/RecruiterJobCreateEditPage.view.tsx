/**
 * Recruiter form for creating or editing an owned Job posting.
 */

import { navigate } from '../../controller/navigateToPath.controller'
import { useRecruiterJobFormController } from '../../controller/pages/RecruiterJobCreateEditPage.controller'
import { AppShell } from '../components/SidebarLayout.view'

type RecruiterJobFormPageProps = {
  jobId?: number
}

export function RecruiterJobFormPage({ jobId }: RecruiterJobFormPageProps) {
  const { isEdit, email, fields, setFields, error, pending, loading, onSubmit, onLogout } = useRecruiterJobFormController(jobId)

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
