/**
 * Login form state and submission with Candidate/Recruiter selector and separate Remember Me.
 */

import { useState, type FormEvent } from 'react'
import { loginAccount, type LoginMode } from '../../model/auth/authAndDashboardApi.model'
import {
  readLastLoginMode,
  writeLastLoginMode,
} from '../../model/auth/lastLoginModeStorage.model'
import { hebrewError } from '../../view/hebrewLabels.view'
import { navigate } from '../navigateToPath.controller'

export function useLoginController() {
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
      setError(hebrewError(err, 'ההתחברות נכשלה.'))
    } finally {
      setPending(false)
    }
  }

  return {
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
  }
}
