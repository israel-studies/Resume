/**
 * Routes authentication, Candidate, Applications, and Recruiter applicant screens.
 */

import { useEffect, useState } from 'react'
import './App.css'
import { getCurrentUser } from './auth/authApi'
import { navigate } from './navigation'
import { CandidateApplicationsPage } from './pages/CandidateApplicationsPage'
import { CandidateCvPage } from './pages/CandidateCvPage'
import { CandidateJobDetailPage } from './pages/CandidateJobDetailPage'
import { CandidateJobsPage } from './pages/CandidateJobsPage'
import { LoginPage } from './pages/LoginPage'
import { RecruiterApplicantsPage } from './pages/RecruiterApplicantsPage'
import { RecruiterApplicationDetailPage } from './pages/RecruiterApplicationDetailPage'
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
    return <CandidateJobsPage />
  }
  if (path === '/candidate/cv') {
    return <CandidateCvPage />
  }
  if (path === '/candidate/applications') {
    return <CandidateApplicationsPage />
  }
  const candidateDetailMatch = path.match(/^\/candidate\/jobs\/(\d+)$/)
  if (candidateDetailMatch) {
    return <CandidateJobDetailPage jobId={Number(candidateDetailMatch[1])} />
  }
  if (path === '/recruiter') {
    return <RecruiterDashboardPage />
  }
  if (path === '/recruiter/jobs/new') {
    return <RecruiterJobFormPage />
  }
  const applicantsMatch = path.match(/^\/recruiter\/jobs\/(\d+)\/applicants$/)
  if (applicantsMatch) {
    return <RecruiterApplicantsPage jobId={Number(applicantsMatch[1])} />
  }
  const recruiterApplicationMatch = path.match(/^\/recruiter\/applications\/(\d+)$/)
  if (recruiterApplicationMatch) {
    return <RecruiterApplicationDetailPage applicationId={Number(recruiterApplicationMatch[1])} />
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
