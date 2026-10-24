/**
 * Shared Hebrew RTL chrome for authenticated Candidate and Recruiter pages.
 */

import type { ReactNode } from 'react'
import { hebrewMode } from './displayLabels'
import { navigate } from '../navigation'

type AppShellProps = {
  mode: 'candidate' | 'recruiter'
  email: string
  current: 'dashboard' | 'jobs' | 'job-create' | 'cv' | 'applications'
  onLogout: () => void
  children: ReactNode
}

function navLinkClass(active: boolean): string {
  return active ? 'nav-link is-active' : 'nav-link'
}

export function AppShell({ mode, email, current, onLogout, children }: AppShellProps) {
  const jobListActive = current === 'dashboard' || current === 'jobs'
  const jobCreateActive = current === 'job-create'

  return (
    <div className={`app-shell is-${mode}`}>
      <aside className="app-sidebar">
        <div className="brand">
          <p className="brand-mark">AI</p>
          <div>
            <p className="brand-title">מערכת גיוס חכמה</p>
            <p className="brand-mode">{hebrewMode(mode)}</p>
          </div>
        </div>
        <nav className="app-nav" aria-label="ניווט ראשי">
          {mode === 'recruiter' ? (
            <div className="nav-group">
              <p className="nav-group-label" id="recruiter-jobs-heading">
                ניהול משרות
              </p>
              <div className="nav-group-links" role="group" aria-labelledby="recruiter-jobs-heading">
                <button
                  type="button"
                  className={navLinkClass(jobListActive)}
                  aria-current={jobListActive ? 'page' : undefined}
                  onClick={() => navigate('/recruiter')}
                >
                  רשימת משרות
                </button>
                <button
                  type="button"
                  className={navLinkClass(jobCreateActive)}
                  aria-current={jobCreateActive ? 'page' : undefined}
                  onClick={() => navigate('/recruiter/jobs/new')}
                >
                  הוספת משרה
                </button>
              </div>
            </div>
          ) : (
            <>
              <button
                type="button"
                className={navLinkClass(current === 'jobs')}
                aria-current={current === 'jobs' ? 'page' : undefined}
                onClick={() => navigate('/candidate')}
              >
                משרות
              </button>
              <button
                type="button"
                className={navLinkClass(current === 'applications')}
                aria-current={current === 'applications' ? 'page' : undefined}
                onClick={() => navigate('/candidate/applications')}
              >
                המועמדויות שלי
              </button>
              <button
                type="button"
                className={navLinkClass(current === 'cv')}
                aria-current={current === 'cv' ? 'page' : undefined}
                onClick={() => navigate('/candidate/cv')}
              >
                קורות החיים
              </button>
            </>
          )}
        </nav>
        <div className="sidebar-account">
          <p className="account-email">
            <span dir="ltr">{email}</span>
          </p>
          <button type="button" className="link-button" onClick={onLogout}>
            התנתקות
          </button>
        </div>
      </aside>
      <div className="app-main">{children}</div>
    </div>
  )
}
