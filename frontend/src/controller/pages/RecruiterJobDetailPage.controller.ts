/**
 * Loads one owned Job for the Recruiter and closes or reopens it.
 */

import { useEffect, useState } from 'react'
import { ApiError, getRecruiterDashboard } from '../../model/auth/authAndDashboardApi.model'
import { closeJob, getOwnedJob, reopenJob, type Job } from '../../model/jobs/recruiterJobsApi.model'
import { hebrewError } from '../../view/hebrewLabels.view'
import { navigate } from '../navigateToPath.controller'
import { logoutAndGoToLogin } from '../session.controller'

export function useRecruiterJobDetailController(jobId: number) {
  const [email, setEmail] = useState('')
  const [job, setJob] = useState<Job | null>(null)
  const [error, setError] = useState('')
  const [pending, setPending] = useState(false)

  useEffect(() => {
    let cancelled = false
    getRecruiterDashboard()
      .then((dashboard) => {
        if (!cancelled) {
          setEmail(dashboard.email)
        }
      })
      .catch((err) => {
        if (cancelled) {
          return
        }
        if (err instanceof ApiError && (err.status === 401 || err.status === 403)) {
          navigate('/login')
        }
      })

    getOwnedJob(jobId)
      .then((data) => {
        if (!cancelled) {
          setJob(data)
        }
      })
      .catch((err) => {
        if (cancelled) {
          return
        }
        if (err instanceof ApiError && (err.status === 401 || err.status === 403 || err.status === 404)) {
          navigate('/recruiter')
          return
        }
        setError(hebrewError(err, 'לא ניתן לטעון את המשרה.'))
      })
    return () => {
      cancelled = true
    }
  }, [jobId])

  async function onToggleStatus() {
    if (job === null) {
      return
    }
    setError('')
    setPending(true)
    try {
      const updated = job.status === 'open' ? await closeJob(job.id) : await reopenJob(job.id)
      setJob(updated)
    } catch (err) {
      setError(hebrewError(err, 'לא ניתן לעדכן את סטטוס המשרה.'))
    } finally {
      setPending(false)
    }
  }

  return { email, job, error, pending, onToggleStatus, onLogout: logoutAndGoToLogin }
}
