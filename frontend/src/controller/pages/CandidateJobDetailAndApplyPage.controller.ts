/**
 * Loads one open Job for the Candidate and applies, withdraws, or updates the Application CV snapshot.
 */

import { useEffect, useState } from 'react'
import {
  getJobApplication,
  submitJobApplication,
  updateJobApplicationCv,
  withdrawApplication,
  type CandidateApplication,
} from '../../model/applications/candidateApplicationsApi.model'
import { ApiError, getCandidateDashboard } from '../../model/auth/authAndDashboardApi.model'
import { getCurrentCv, type CandidateCv } from '../../model/cvs/candidateCvApi.model'
import { getOpenJob, type CandidateJob } from '../../model/jobs/candidateJobSearchApi.model'
import { confirmDialog } from '../../view/components/ConfirmDialog.view'
import { hebrewError } from '../../view/hebrewLabels.view'
import { navigate } from '../navigateToPath.controller'
import { logoutAndGoToLogin } from '../session.controller'

export function useCandidateJobDetailController(jobId: number) {
  const [email, setEmail] = useState('')
  const [job, setJob] = useState<CandidateJob | null>(null)
  const [application, setApplication] = useState<CandidateApplication | null>(null)
  const [cv, setCv] = useState<CandidateCv | null>(null)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [pending, setPending] = useState(false)

  useEffect(() => {
    let cancelled = false
    Promise.all([
      getCandidateDashboard(),
      getOpenJob(jobId),
      getJobApplication(jobId),
      getCurrentCv(),
    ])
      .then(([dashboard, jobData, currentApplication, currentCv]) => {
        if (cancelled) {
          return
        }
        setEmail(dashboard.email)
        setJob(jobData)
        setApplication(currentApplication)
        setCv(currentCv)
      })
      .catch((err) => {
        if (cancelled) {
          return
        }
        if (err instanceof ApiError && (err.status === 401 || err.status === 403)) {
          navigate('/login')
          return
        }
        setError(hebrewError(err, 'המשרה אינה זמינה.'))
      })
    return () => {
      cancelled = true
    }
  }, [jobId])


  async function onApply() {
    setError('')
    setNotice('')
    setPending(true)
    try {
      const submitted = await submitJobApplication(jobId)
      setApplication(submitted)
      setNotice(application?.status === 'withdrawn' ? 'המועמדות הוגשה מחדש.' : 'המועמדות הוגשה.')
    } catch (err) {
      setError(hebrewError(err, 'לא ניתן להגיש מועמדות.'))
    } finally {
      setPending(false)
    }
  }

  async function onWithdraw() {
    if (application === null) {
      return
    }
    if (!(await confirmDialog('לבטל את המועמדות למשרה זו? המועמדות תישמר בהיסטוריה.'))) {
      return
    }
    setError('')
    setNotice('')
    setPending(true)
    try {
      const withdrawn = await withdrawApplication(application.id)
      setApplication(withdrawn)
      setNotice('המועמדות בוטלה.')
    } catch (err) {
      setError(hebrewError(err, 'לא ניתן לבטל את המועמדות.'))
    } finally {
      setPending(false)
    }
  }

  async function onUpdateSnapshot() {
    if (!(await confirmDialog('לעדכן את קורות החיים במועמדות לפי קורות החיים הנוכחיים?'))) {
      return
    }
    setError('')
    setNotice('')
    setPending(true)
    try {
      const updated = await updateJobApplicationCv(jobId)
      setApplication(updated)
      setNotice('קורות החיים במועמדות עודכנו.')
    } catch (err) {
      setError(hebrewError(err, 'לא ניתן לעדכן את קורות החיים במועמדות.'))
    } finally {
      setPending(false)
    }
  }

  const canUpdateSnapshot =
    application !== null && application.status === 'submitted' && job !== null && job.status === 'open'
  const canWithdraw = application !== null && application.status === 'submitted'
  const canResubmit =
    application !== null && application.status === 'withdrawn' && job !== null && job.status === 'open'

  return {
    email,
    job,
    application,
    cv,
    error,
    notice,
    pending,
    canUpdateSnapshot,
    canWithdraw,
    canResubmit,
    onApply,
    onWithdraw,
    onUpdateSnapshot,
    onLogout: logoutAndGoToLogin,
  }
}
