/**
 * Routes authentication and recruiter job screens from the current path.
 */

import { useEffect, useState } from 'react'
import './App.css'
import { getCurrentUser } from './auth/authApi'
import { navigate } from './navigation'
import { CandidateDashboardPage } from './pages/CandidateDashboardPage'
import { LoginPage } from './pages/LoginPage'
import { RecruiterDashboardPage } from './pages/RecruiterDashboardPage'
import { RecruiterJobDetailPage } from './pages/RecruiterJobDetailPage'
import { RecruiterJobFormPage } from './pages/RecruiterJobFormPage'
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
  if (path === '/recruiter/jobs/new') {
    return <RecruiterJobFormPage />
  }
  const editMatch = path.match(/^\/recruiter\/jobs\/(\d+)\/edit$/)
  if (editMatch) {
    return <RecruiterJobFormPage jobId={Number(editMatch[1])} />
  }
  const detailMatch = path.match(/^\/recruiter\/jobs\/(\d+)$/)
  if (detailMatch) {
    return <RecruiterJobDetailPage jobId={Number(detailMatch[1])} />
  }

  return (
    <main className="page-message">
      <p>טוען…</p>
    </main>
  )
}
