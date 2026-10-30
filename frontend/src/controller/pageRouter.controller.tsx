/**
 * Routes authentication, Candidate, Applications, and Recruiter applicant screens.
 */

import { useEffect, useState } from 'react'
import '../view/styles/appComponents.css'
import { getCurrentUser } from '../model/auth/authAndDashboardApi.model'
import { navigate } from './navigateToPath.controller'
import { CandidateApplicationsPage } from '../view/pages/CandidateMyApplicationsPage.view'
import { CandidateCvPage } from '../view/pages/CandidateCvManagementPage.view'
import { CandidateJobDetailPage } from '../view/pages/CandidateJobDetailAndApplyPage.view'
import { CandidateJobsPage } from '../view/pages/CandidateJobSearchPage.view'
import { LoginPage } from '../view/pages/LoginPage.view'
import { RecruiterApplicantsPage } from '../view/pages/RecruiterJobApplicantsPage.view'
import { RecruiterApplicationDetailPage } from '../view/pages/RecruiterApplicationReviewPage.view'
import { RecruiterDashboardPage } from '../view/pages/RecruiterJobsDashboardPage.view'
import { RecruiterJobDetailPage } from '../view/pages/RecruiterJobDetailPage.view'
import { RecruiterJobFormPage } from '../view/pages/RecruiterJobCreateEditPage.view'
import { RegisterPage } from '../view/pages/RegisterPage.view'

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
