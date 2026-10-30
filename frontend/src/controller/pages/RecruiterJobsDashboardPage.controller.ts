/**
 * Loads the Recruiter dashboard and filters owned Jobs by search and chip facets.
 */

import { useEffect, useState } from 'react'
import {
  ApiError,
  getRecruiterDashboard,
  type RecruiterDashboardView,
} from '../../model/auth/authAndDashboardApi.model'
import { jobRegions, jobTopics } from '../../model/jobs/jobFilterCategories.model'
import { ALL, countOptions } from '../../model/filterOptionCounts.model'
import { hebrewError } from '../../view/hebrewLabels.view'
import { navigate } from '../navigateToPath.controller'
import { logoutAndGoToLogin } from '../session.controller'

type DashboardJob = RecruiterDashboardView['jobs'][number]
export type FilterKey = 'status' | 'region' | 'topic' | 'applicants'

export const STATUS_OPTIONS = [
  { value: 'open', label: 'פתוחה' },
  { value: 'closed', label: 'סגורה' },
]
export const APPLICANT_OPTIONS = [
  { value: 'with', label: 'יש מועמדים' },
  { value: 'without', label: 'ללא מועמדים' },
]

const jobStatus = (job: DashboardJob) => [job.status]
const jobApplicants = (job: DashboardJob) => [job.applicant_count > 0 ? 'with' : 'without']

export function useRecruiterDashboardController() {
  const [view, setView] = useState<RecruiterDashboardView | null>(null)
  const [error, setError] = useState('')
  const [search, setSearch] = useState('')
  const [filters, setFilters] = useState<Record<FilterKey, string>>({
    status: ALL,
    region: ALL,
    topic: ALL,
    applicants: ALL,
  })

  useEffect(() => {
    let cancelled = false
    getRecruiterDashboard()
      .then((dashboard) => {
        if (!cancelled) {
          setView(dashboard)
        }
      })
      .catch((err) => {
        if (cancelled) {
          return
        }
        if (err instanceof ApiError && (err.status === 401 || err.status === 403)) {
          navigate('/login')
          return
        }
        setError(hebrewError(err, 'לא ניתן לטעון את לוח הבקרה.'))
      })
    return () => {
      cancelled = true
    }
  }, [])

  // Only used by the view once view !== null; [] keeps the hook unconditional while loading.
  const jobs = view?.jobs ?? []
  const term = search.trim().toLowerCase()
  const facets: Record<FilterKey, (job: DashboardJob) => string[]> = {
    status: jobStatus,
    region: jobRegions,
    topic: jobTopics,
    applicants: jobApplicants,
  }
  // skip lets each chip group count against the other active filters only.
  const matches = (job: DashboardJob, skip?: FilterKey) =>
    (!term || `${job.title} ${job.location}`.toLowerCase().includes(term)) &&
    (Object.keys(facets) as FilterKey[]).every(
      (key) => key === skip || filters[key] === ALL || facets[key](job).includes(filters[key]),
    )
  const visibleJobs = jobs.filter((job) => matches(job))
  const filtering = term !== '' || Object.values(filters).some((value) => value !== ALL)
  const pool = (key: FilterKey) => jobs.filter((job) => matches(job, key))
  const setFilter = (key: FilterKey) => (value: string) =>
    setFilters((current) => ({ ...current, [key]: value }))
  const countFacetOptions = (
    items: DashboardJob[],
    key: FilterKey,
    options: { value: string; label: string }[],
  ) => countOptions(items, options, facets[key])

  function clearFilters() {
    setSearch('')
    setFilters({ status: ALL, region: ALL, topic: ALL, applicants: ALL })
  }

  return {
    view,
    error,
    search,
    setSearch,
    filters,
    jobs,
    visibleJobs,
    filtering,
    pool,
    setFilter,
    countFacetOptions,
    clearFilters,
    onLogout: logoutAndGoToLogin,
  }
}
