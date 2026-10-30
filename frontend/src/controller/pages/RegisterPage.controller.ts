/**
 * Registration form state and submission: email and password only.
 */

import { useState, type FormEvent } from 'react'
import { ApiError, registerAccount } from '../../model/auth/authAndDashboardApi.model'
import { hebrewError } from '../../view/hebrewLabels.view'
import { navigate } from '../navigateToPath.controller'

export function useRegisterController() {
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

  return { email, setEmail, password, setPassword, error, pending, onSubmit }
}
