/**
 * Mode switching and remembered account email for the shared AppShell sidebar.
 */

import { useEffect, useState } from 'react'
import { switchMode } from '../../model/auth/authAndDashboardApi.model'
import { writeLastLoginMode } from '../../model/auth/lastLoginModeStorage.model'
import { navigate } from '../navigateToPath.controller'

// Last known account email, so the sidebar stays filled while the next page loads.
let lastEmail = ''

export function useSidebarLayoutController(mode: 'candidate' | 'recruiter', email: string) {
  useEffect(() => {
    if (email) {
      lastEmail = email
    }
  }, [email])
  const shownEmail = email || lastEmail
  const otherMode = mode === 'recruiter' ? 'candidate' : 'recruiter'
  const [switching, setSwitching] = useState(false)
  const [switchError, setSwitchError] = useState('')

  async function onSwitchMode() {
    setSwitching(true)
    setSwitchError('')
    try {
      await switchMode(otherMode)
      writeLastLoginMode(otherMode)
      navigate(otherMode === 'recruiter' ? '/recruiter' : '/candidate')
    } catch {
      setSwitchError('לא ניתן לעבור מצב. נסו להתחבר מחדש.')
      setSwitching(false)
    }
  }

  return { shownEmail, otherMode, switching, switchError, onSwitchMode }
}
