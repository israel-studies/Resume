/**
 * Stores the last selected login mode as a client-side UX preference only.
 */

export const LAST_LOGIN_MODE_KEY = 'aiRecruitment.lastLoginMode'

export type LoginMode = 'candidate' | 'recruiter'

export function readLastLoginMode(): LoginMode {
  return window.localStorage.getItem(LAST_LOGIN_MODE_KEY) === 'recruiter'
    ? 'recruiter'
    : 'candidate'
}

export function writeLastLoginMode(mode: LoginMode): void {
  window.localStorage.setItem(LAST_LOGIN_MODE_KEY, mode)
}
