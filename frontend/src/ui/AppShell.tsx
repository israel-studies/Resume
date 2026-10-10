/**
 * Shared Hebrew RTL chrome for authenticated Candidate and Recruiter pages.
 */

import type { ReactNode } from 'react'
import { hebrewMode } from './displayLabels'
import { navigate } from '../navigation'

type AppShellProps = {
  mode: 'candidate' | 'recruiter'
  email: string
  current: 'dashboard' | 'jobs' | 'cv' | 'applications'
  onLogout: () => void
  children: ReactNode
}

export function AppShell({ mode, email, current, onLogout, children }: AppShellProps) {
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
          <button
            type="button"
            className={current === 'dashboard' ? 'nav-link is-active' : 'nav-link'}
            aria-current={current === 'dashboard' ? 'page' : undefined}
            onClick={() => navigate(mode === 'recruiter' ? '/recruiter' : '/candidate')}
          >
            לוח בקרה
          </button>
          <button
            type="button"
            className={current === 'jobs' ? 'nav-link is-active' : 'nav-link'}
            aria-current={current === 'jobs' ? 'page' : undefined}
            onClick={() => navigate(mode === 'recruiter' ? '/recruiter' : '/candidate')}
          >
            משרות
          </button>
          {mode === 'candidate' ? (
            <>
              <button
                type="button"
                className={current === 'applications' ? 'nav-link is-active' : 'nav-link'}
                aria-current={current === 'applications' ? 'page' : undefined}
                onClick={() => navigate('/candidate/applications')}
              >
                המועמדויות שלי
              </button>
              <button
                type="button"
                className={current === 'cv' ? 'nav-link is-active' : 'nav-link'}
                aria-current={current === 'cv' ? 'page' : undefined}
                onClick={() => navigate('/candidate/cv')}
              >
                קורות החיים
              </button>
            </>
          ) : null}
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
