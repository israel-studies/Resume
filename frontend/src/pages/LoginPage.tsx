/**
 * Login screen with Candidate/Recruiter selector and separate Remember Me.
 */

import { useState, type FormEvent } from 'react'
import { ApiError, loginAccount, type LoginMode } from '../auth/authApi'
import {
  readLastLoginMode,
  writeLastLoginMode,
} from '../auth/loginModePreference'
import { navigate } from '../navigation'

export function LoginPage() {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [mode, setMode] = useState<LoginMode>(readLastLoginMode)
  const [rememberMe, setRememberMe] = useState(false)
  const [error, setError] = useState('')
  const [pending, setPending] = useState(false)

  async function onSubmit(event: FormEvent) {
    event.preventDefault()
    setError('')
    setPending(true)
    try {
      const session = await loginAccount(email, password, mode, rememberMe)
      writeLastLoginMode(session.mode)
      navigate(session.mode === 'recruiter' ? '/recruiter' : '/candidate')
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Login failed')
    } finally {
      setPending(false)
    }
  }

  return (
    <main className="auth-page">
      <section className="auth-card">
        <h1>Log in</h1>
        <p className="auth-lead">
          Use the same account as Candidate or Recruiter. Access is decided
          by the server session, not by this selector.
        </p>
        <form onSubmit={onSubmit}>
          <label htmlFor="login-email">Email</label>
          <input
            id="login-email"
            name="email"
            type="email"
            autoComplete="email"
            required
            value={email}
            onChange={(event) => setEmail(event.target.value)}
          />
          <label htmlFor="login-password">Password</label>
          <input
            id="login-password"
            name="password"
            type="password"
            autoComplete="current-password"
            required
            value={password}
            onChange={(event) => setPassword(event.target.value)}
          />

          <fieldset className="mode-fieldset">
            <legend>Login mode</legend>
            <label className="choice">
              <input
                type="radio"
                name="mode"
                value="candidate"
                checked={mode === 'candidate'}
                onChange={() => setMode('candidate')}
              />
              Candidate
            </label>
            <label className="choice">
              <input
                type="radio"
                name="mode"
                value="recruiter"
                checked={mode === 'recruiter'}
                onChange={() => setMode('recruiter')}
              />
              Recruiter
            </label>
          </fieldset>

          <label className="choice remember-me">
            <input
              type="checkbox"
              name="remember_me"
              checked={rememberMe}
              onChange={(event) => setRememberMe(event.target.checked)}
            />
            Remember Me
          </label>
          <p className="field-hint">
            Remember Me keeps this browser signed in. It is separate from
            the last selected login mode.
          </p>

          {error ? <p className="form-error">{error}</p> : null}
          <button type="submit" disabled={pending}>
            {pending ? 'Signing in…' : 'Log in'}
          </button>
        </form>
        <p className="auth-footer">
          Need an account?{' '}
          <button type="button" className="link-button" onClick={() => navigate('/register')}>
            Register
          </button>
        </p>
      </section>
    </main>
  )
}
