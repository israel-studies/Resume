/**
 * Login screen with Candidate/Recruiter selector and separate Remember Me.
 */

import { navigate } from '../../controller/navigateToPath.controller'
import { useLoginController } from '../../controller/pages/LoginPage.controller'

export function LoginPage() {
  const {
    email,
    setEmail,
    password,
    setPassword,
    mode,
    setMode,
    rememberMe,
    setRememberMe,
    error,
    pending,
    onSubmit,
  } = useLoginController()

  return (
    <main className="auth-page">
      <section className="auth-card">
        <p className="auth-kicker">מערכת גיוס חכמה</p>
        <h1>התחברות</h1>
        <p className="auth-lead">ברוכים הבאים למערכת הגיוס החכמה</p>
        <form onSubmit={onSubmit}>
          <label htmlFor="login-email">אימייל</label>
          <input
            id="login-email"
            name="email"
            type="email"
            dir="ltr"
            autoComplete="email"
            required
            value={email}
            onChange={(event) => setEmail(event.target.value)}
          />
          <label htmlFor="login-password">סיסמה</label>
          <input
            id="login-password"
            name="password"
            type="password"
            dir="ltr"
            autoComplete="current-password"
            required
            value={password}
            onChange={(event) => setPassword(event.target.value)}
          />

          <fieldset className="mode-fieldset">
            <legend>כניסה בתור</legend>
            <div className="mode-options">
              <label className={mode === 'candidate' ? 'mode-card is-selected' : 'mode-card'}>
                <input
                  type="radio"
                  name="mode"
                  value="candidate"
                  checked={mode === 'candidate'}
                  onChange={() => setMode('candidate')}
                />
                <span>מועמד</span>
              </label>
              <label className={mode === 'recruiter' ? 'mode-card is-selected' : 'mode-card'}>
                <input
                  type="radio"
                  name="mode"
                  value="recruiter"
                  checked={mode === 'recruiter'}
                  onChange={() => setMode('recruiter')}
                />
                <span>מגייס</span>
              </label>
            </div>
          </fieldset>

          <label className="choice remember-me">
            <input
              type="checkbox"
              name="remember_me"
              checked={rememberMe}
              onChange={(event) => setRememberMe(event.target.checked)}
            />
            זכור אותי
          </label>
          <p className="field-hint">
            אפשרות זו שומרת את ההתחברות בדפדפן. היא נפרדת מבחירת המועמד או המגייס.
          </p>

          {error ? <p className="form-error" role="alert">{error}</p> : null}
          <button type="submit" disabled={pending}>
            {pending ? 'מתחבר…' : 'התחברות'}
          </button>
        </form>
        <p className="auth-footer">
          אין לך חשבון?{' '}
          <button type="button" className="link-button" onClick={() => navigate('/register')}>
            הרשמה
          </button>
        </p>
      </section>
    </main>
  )
}
