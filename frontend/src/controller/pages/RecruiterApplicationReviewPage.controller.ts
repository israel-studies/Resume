/**
 * Loads one owned-Job Application for the Recruiter, opens its CV file,
 * retries the AI evaluation, and saves the final accept/reject decision.
 */

import { useEffect, useRef, useState } from 'react'
import {
  decideApplication,
  getApplicationCvFileUrl,
  getRecruiterApplication,
  retryAiEvaluation,
  type RecruiterApplicationDetail,
  type RecruiterDecision,
} from '../../model/applications/recruiterApplicationsApi.model'
import { ApiError, getRecruiterDashboard } from '../../model/auth/authAndDashboardApi.model'
import { confirmDialog } from '../../view/components/ConfirmDialog.view'
import { hebrewError } from '../../view/hebrewLabels.view'
import { navigate } from '../navigateToPath.controller'
import { logoutAndGoToLogin } from '../session.controller'

export function useRecruiterApplicationDetailController(applicationId: number) {
  const [email, setEmail] = useState('')
  const [application, setApplication] = useState<RecruiterApplicationDetail | null>(null)
  const [error, setError] = useState('')
  const [pending, setPending] = useState(false)
  const [deciding, setDeciding] = useState(false)
  const [retryError, setRetryError] = useState('')
  const decidingRef = useRef(false)

  useEffect(() => {
    let cancelled = false
    Promise.all([getRecruiterDashboard(), getRecruiterApplication(applicationId)])
      .then(([dashboard, detail]) => {
        if (cancelled) {
          return
        }
        setEmail(dashboard.email)
        setApplication(detail)
      })
      .catch((err) => {
        if (cancelled) {
          return
        }
        if (err instanceof ApiError && (err.status === 401 || err.status === 403 || err.status === 404)) {
          navigate('/recruiter')
          return
        }
        setError(hebrewError(err, 'לא ניתן לטעון את פרטי המועמד.'))
      })
    return () => {
      cancelled = true
    }
  }, [applicationId])

  async function onOpenFile() {
    setError('')
    setPending(true)
    try {
      const access = await getApplicationCvFileUrl(applicationId)
      window.open(access.url, '_blank', 'noopener,noreferrer')
    } catch (err) {
      setError(hebrewError(err, 'לא ניתן לפתוח את קובץ קורות החיים.'))
    } finally {
      setPending(false)
    }
  }

  async function onRetryEvaluation() {
    setRetryError('')
    setPending(true)
    try {
      setApplication(await retryAiEvaluation(applicationId))
    } catch (err) {
      setRetryError(hebrewError(err, 'לא ניתן לשלוח את ההערכה מחדש. נסו שוב מאוחר יותר.'))
    } finally {
      setPending(false)
    }
  }

  async function onDecide(status: RecruiterDecision) {
    if (decidingRef.current) {
      return
    }
    const question =
      status === 'accepted' ? 'לאשר את קבלת המועמדות? ההחלטה סופית.' : 'לאשר את דחיית המועמדות? ההחלטה סופית.'
    if (!(await confirmDialog(question))) {
      return
    }
    decidingRef.current = true
    setDeciding(true)
    setError('')
    try {
      setApplication(await decideApplication(applicationId, status))
    } catch (err) {
      setError(hebrewError(err, 'לא ניתן לשמור את ההחלטה. נסו שוב.'))
      if (err instanceof ApiError && err.status === 409) {
        const current = await getRecruiterApplication(applicationId).catch(() => null)
        if (current) {
          setApplication(current)
        }
      }
    } finally {
      decidingRef.current = false
      setDeciding(false)
    }
  }

  return {
    email,
    application,
    error,
    pending,
    deciding,
    retryError,
    onOpenFile,
    onRetryEvaluation,
    onDecide,
    onLogout: logoutAndGoToLogin,
  }
}
