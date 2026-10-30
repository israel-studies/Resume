/**
 * Loads one owned Job and its applicants for the Recruiter, including withdrawn historical rows.
 */

import { useEffect, useState } from 'react'
import {
  listJobApplications,
  type RecruiterApplicationSummary,
} from '../../model/applications/recruiterApplicationsApi.model'
import { ApiError, getRecruiterDashboard } from '../../model/auth/authAndDashboardApi.model'
import { getOwnedJob, type Job } from '../../model/jobs/recruiterJobsApi.model'
import { hebrewError } from '../../view/hebrewLabels.view'
import { navigate } from '../navigateToPath.controller'
import { logoutAndGoToLogin } from '../session.controller'

export function useRecruiterApplicantsController(jobId: number) {
  const [email, setEmail] = useState('')
  const [job, setJob] = useState<Job | null>(null)
  const [applications, setApplications] = useState<RecruiterApplicationSummary[] | null>(null)
  const [error, setError] = useState('')

  useEffect(() => {
    let cancelled = false
    Promise.all([getRecruiterDashboard(), getOwnedJob(jobId), listJobApplications(jobId)])
      .then(([dashboard, ownedJob, rows]) => {
        if (cancelled) {
          return
        }
        setEmail(dashboard.email)
        setJob(ownedJob)
        setApplications(rows)
      })
      .catch((err) => {
        if (cancelled) {
          return
        }
        if (err instanceof ApiError && (err.status === 401 || err.status === 403 || err.status === 404)) {
          navigate('/recruiter')
          return
        }
        setError(hebrewError(err, 'לא ניתן לטעון את המועמדים.'))
      })
    return () => {
      cancelled = true
    }
  }, [jobId])

  return { email, job, applications, error, onLogout: logoutAndGoToLogin }
}
