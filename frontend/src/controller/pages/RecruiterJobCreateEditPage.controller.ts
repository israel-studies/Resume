/**
 * Loads, creates and saves an owned Job posting for the Recruiter form.
 */

import { useEffect, useState, type FormEvent } from 'react'
import { ApiError, getRecruiterDashboard } from '../../model/auth/authAndDashboardApi.model'
import {
  createJob,
  getOwnedJob,
  updateJob,
  type JobFields,
} from '../../model/jobs/recruiterJobsApi.model'
import { hebrewError } from '../../view/hebrewLabels.view'
import { navigate } from '../navigateToPath.controller'
import { logoutAndGoToLogin } from '../session.controller'

const emptyFields: JobFields = {
  title: '',
  description: '',
  requirements: '',
  location: '',
}

export function useRecruiterJobFormController(jobId: number | undefined) {
  const isEdit = jobId !== undefined
  const [email, setEmail] = useState('')
  const [fields, setFields] = useState<JobFields>(emptyFields)
  const [error, setError] = useState('')
  const [pending, setPending] = useState(false)
  const [loading, setLoading] = useState(true)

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

    if (jobId === undefined) {
      setLoading(false)
      return () => {
        cancelled = true
      }
    }

    getOwnedJob(jobId)
      .then((job) => {
        if (!cancelled) {
          setFields({
            title: job.title,
            description: job.description,
            requirements: job.requirements,
            location: job.location,
          })
          setLoading(false)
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
        setLoading(false)
      })
    return () => {
      cancelled = true
    }
  }, [jobId])

  async function onSubmit(event: FormEvent) {
    event.preventDefault()
    setError('')
    setPending(true)
    try {
      const job = isEdit && jobId !== undefined
        ? await updateJob(jobId, fields)
        : await createJob(fields)
      navigate(`/recruiter/jobs/${job.id}`)
    } catch (err) {
      setError(hebrewError(err, 'לא ניתן לשמור את המשרה.'))
    } finally {
      setPending(false)
    }
  }

  return { isEdit, email, fields, setFields, error, pending, loading, onSubmit, onLogout: logoutAndGoToLogin }
}
