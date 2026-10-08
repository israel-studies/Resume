/**
 * Mode-neutral registration screen: email and password only.
 */

import { useState, type FormEvent } from 'react'
import { ApiError, registerAccount } from '../auth/authApi'
import { navigate } from '../navigation'
import { hebrewError } from '../ui/displayLabels'

export function RegisterPage() {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [pending, setPending] = useState(false)

  async function onSubmit(event: FormEvent) {
    event.preventDefault()
    setError('')
    setPending(true)
    try {
      await registerAccount(email, password)
      navigate('/login')
    } catch (err) {
      setError(hebrewError(err instanceof ApiError ? err : err, 'יצירת החשבון נכשלה.'))
    } finally {
      setPending(false)
    }
  }

  return (
    <main className="auth-page">
      <section className="auth-card">
        <p className="auth-kicker">מערכת גיוס חכמה</p>
        <h1>יצירת חשבון</h1>
        <p className="auth-lead">
          יוצרים חשבון אחד משותף. בחירת מועמד או מגייס תתבצע במסך ההתחברות.
        </p>
        <form onSubmit={onSubmit}>
          <label htmlFor="register-email">אימייל</label>
          <input
            id="register-email"
            name="email"
            type="email"
            dir="ltr"
            autoComplete="email"
            required
            value={email}
            onChange={(event) => setEmail(event.target.value)}
          />
          <label htmlFor="register-password">סיסמה</label>
          <input
            id="register-password"
            name="password"
            type="password"
            dir="ltr"
            autoComplete="new-password"
            minLength={8}
            required
            value={password}
            onChange={(event) => setPassword(event.target.value)}
          />
          <p className="field-hint">הסיסמה חייבת להכיל לפחות 8 תווים.</p>
          {error ? <p className="form-error" role="alert">{error}</p> : null}
          <button type="submit" disabled={pending}>
            {pending ? 'יוצר חשבון…' : 'יצירת חשבון'}
          </button>
        </form>
        <p className="auth-footer">
          כבר יש לך חשבון?{' '}
          <button type="button" className="link-button" onClick={() => navigate('/login')}>
            התחברות
          </button>
        </p>
      </section>
    </main>
  )
}
