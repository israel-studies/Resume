/**
 * Loads the Candidate's owned Applications, filters them, and withdraws or resubmits them.
 */

import { useEffect, useState } from 'react'
import {
  listMyApplications,
  submitJobApplication,
  withdrawApplication,
  type CandidateApplicationSummary,
} from '../../model/applications/candidateApplicationsApi.model'
import { ApiError, getCandidateDashboard, type DashboardView } from '../../model/auth/authAndDashboardApi.model'
import { ALL, countOptions } from '../../model/filterOptionCounts.model'
import { confirmDialog } from '../../view/components/ConfirmDialog.view'
import { hebrewError } from '../../view/hebrewLabels.view'
import { navigate } from '../navigateToPath.controller'
import { logoutAndGoToLogin } from '../session.controller'

const STATUS_OPTIONS = [
  { value: 'submitted', label: 'הוגשה' },
  { value: 'accepted', label: 'התקבלה' },
  { value: 'rejected', label: 'נדחתה' },
  { value: 'withdrawn', label: 'בוטלה' },
]
const JOB_STATUS_OPTIONS = [
  { value: 'open', label: 'פתוחה' },
  { value: 'closed', label: 'סגורה' },
]

export function useCandidateApplicationsController() {
  const [view, setView] = useState<DashboardView | null>(null)
  const [applications, setApplications] = useState<CandidateApplicationSummary[] | null>(null)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [pendingId, setPendingId] = useState<number | null>(null)
  const [statusFilter, setStatusFilter] = useState(ALL)
  const [jobStatusFilter, setJobStatusFilter] = useState(ALL)

  useEffect(() => {
    let cancelled = false
    Promise.all([getCandidateDashboard(), listMyApplications()])
      .then(([dashboard, rows]) => {
        if (cancelled) {
          return
        }
        setView(dashboard)
        setApplications(rows)
      })
      .catch((err) => {
        if (cancelled) {
          return
        }
        if (err instanceof ApiError && (err.status === 401 || err.status === 403)) {
          navigate('/login')
          return
        }
        setError(hebrewError(err, 'לא ניתן לטעון את המועמדויות.'))
      })
    return () => {
      cancelled = true
    }
  }, [])


  async function onWithdraw(row: CandidateApplicationSummary) {
    if (!(await confirmDialog('לבטל את המועמדות למשרה זו? המועמדות תישמר בהיסטוריה.'))) {
      return
    }
    setError('')
    setNotice('')
    setPendingId(row.id)
    try {
      const withdrawn = await withdrawApplication(row.id)
      setApplications((current) =>
        (current ?? []).map((item) =>
          item.id === row.id ? { ...item, status: withdrawn.status } : item,
        ),
      )
      setNotice('המועמדות בוטלה.')
    } catch (err) {
      setError(hebrewError(err, 'לא ניתן לבטל את המועמדות.'))
    } finally {
      setPendingId(null)
    }
  }

  async function onResubmit(row: CandidateApplicationSummary) {
    setError('')
    setNotice('')
    setPendingId(row.id)
    try {
      const submitted = await submitJobApplication(row.job_id)
      setApplications((current) =>
        (current ?? []).map((item) =>
          item.id === row.id ? { ...item, status: submitted.status } : item,
        ),
      )
      setNotice('המועמדות הוגשה מחדש.')
    } catch (err) {
      setError(hebrewError(err, 'לא ניתן להגיש מועמדות מחדש.'))
    } finally {
      setPendingId(null)
    }
  }

  const rows = applications ?? []
  const byStatus = (row: CandidateApplicationSummary) => statusFilter === ALL || row.status === statusFilter
  const byJobStatus = (row: CandidateApplicationSummary) =>
    jobStatusFilter === ALL || row.job_status === jobStatusFilter
  const statusPool = rows.filter(byJobStatus)
  const jobStatusPool = rows.filter(byStatus)
  const visible = rows.filter((row) => byStatus(row) && byJobStatus(row))
  const filtering = statusFilter !== ALL || jobStatusFilter !== ALL

  function clearFilters() {
    setStatusFilter(ALL)
    setJobStatusFilter(ALL)
  }

  const statusOptions = countOptions(statusPool, STATUS_OPTIONS, (row) => [row.status])
  const jobStatusOptions = countOptions(jobStatusPool, JOB_STATUS_OPTIONS, (row) => [row.job_status])

  return {
    view,
    applications,
    error,
    notice,
    pendingId,
    statusFilter,
    setStatusFilter,
    jobStatusFilter,
    setJobStatusFilter,
    statusPool,
    jobStatusPool,
    statusOptions,
    jobStatusOptions,
    visible,
    filtering,
    clearFilters,
    onWithdraw,
    onResubmit,
    onLogout: logoutAndGoToLogin,
  }
}
