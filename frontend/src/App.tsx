/**
 * Routes the authentication screens from the current browser path.
 */

import { useEffect, useState } from 'react'
import './App.css'
import { getCurrentUser } from './auth/authApi'
import { navigate } from './navigation'
import { CandidateDashboardPage } from './pages/CandidateDashboardPage'
import { LoginPage } from './pages/LoginPage'
import { RecruiterDashboardPage } from './pages/RecruiterDashboardPage'
import { RegisterPage } from './pages/RegisterPage'

function usePath() {
  const [path, setPath] = useState(window.location.pathname)

  useEffect(() => {
    function onPopState() {
      setPath(window.location.pathname)
    }

    window.addEventListener('popstate', onPopState)
    return () => window.removeEventListener('popstate', onPopState)
  }, [])

  return path
}

export default function App() {
  const path = usePath()

  useEffect(() => {
    if (path !== '/' && path !== '') {
      return
    }

    getCurrentUser()
      .then((user) => {
        navigate(user.mode === 'recruiter' ? '/recruiter' : '/candidate')
      })
      .catch(() => {
        navigate('/login')
      })
  }, [path])

  if (path === '/register') {
    return <RegisterPage />
  }
  if (path === '/login') {
    return <LoginPage />
  }
  if (path === '/candidate') {
    return <CandidateDashboardPage />
  }
  if (path === '/recruiter') {
    return <RecruiterDashboardPage />
  }

  return (
    <main className="auth-page">
      <p>Loading…</p>
    </main>
  )
}
