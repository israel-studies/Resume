/**
 * Candidate home: loads the Candidate dashboard, searches open Jobs, and filters them by chip facets.
 */

// ORIGINAL CODE BEFORE PARALLEL REQUEST OPTIMIZATION — Preserved for easy rollback if issues are discovered.
// import { useEffect, useState, type FormEvent } from 'react'
import { useEffect, useRef, useState, type FormEvent } from 'react'
import {
  ApiError,
  getCandidateDashboard,
  type DashboardView,
} from '../../model/auth/authAndDashboardApi.model'
import { searchOpenJobs, type CandidateJob } from '../../model/jobs/candidateJobSearchApi.model'
import {
  REGION_OPTIONS,
  TOPIC_OPTIONS,
  WORK_MODEL_OPTIONS,
  jobRegions,
  jobTopics,
  jobWorkModels,
} from '../../model/jobs/jobFilterCategories.model'
import { ALL, countOptions } from '../../model/filterOptionCounts.model'
import { hebrewError } from '../../view/hebrewLabels.view'
import { navigate } from '../navigateToPath.controller'
import { logoutAndGoToLogin } from '../session.controller'

export function useCandidateJobsController() {
  const [view, setView] = useState<DashboardView | null>(null)
  const [query, setQuery] = useState('')
  const [submittedQuery, setSubmittedQuery] = useState('')
  const [jobs, setJobs] = useState<CandidateJob[] | null>(null)
  const [error, setError] = useState('')
  const [pending, setPending] = useState(false)
  const [region, setRegion] = useState(ALL)
  const [topic, setTopic] = useState(ALL)
  const [workModel, setWorkModel] = useState(ALL)
  const viewRef = useRef<DashboardView | null>(null)

  useEffect(() => {
    let cancelled = false
    getCandidateDashboard()
      .then((data) => {
        if (!cancelled) {
          viewRef.current = data
          setView(data)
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
        setError(hebrewError(err, 'לא ניתן לטעון את אזור המועמד.'))
      })
    return () => {
      cancelled = true
    }
  }, [])

  useEffect(() => {
    // ORIGINAL CODE BEFORE PARALLEL REQUEST OPTIMIZATION — Preserved for easy rollback if issues are discovered.
    // if (view === null) {
    //   return
    // }
    let cancelled = false
    setPending(true)
    searchOpenJobs(submittedQuery)
      .then((results) => {
        // ORIGINAL CODE BEFORE PARALLEL REQUEST OPTIMIZATION — Preserved for easy rollback if issues are discovered.
        // if (!cancelled) {
        //   setJobs(results)
        //   setError('')
        // }
        if (cancelled) {
          return
        }
        setJobs(results)
        if (viewRef.current !== null) {
          setError('')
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
        // ORIGINAL CODE BEFORE PARALLEL REQUEST OPTIMIZATION — Preserved for easy rollback if issues are discovered.
        // setError(hebrewError(err, 'לא ניתן לטעון את המשרות.'))
        setError((current) =>
          viewRef.current === null && current
            ? current
            : hebrewError(err, 'לא ניתן לטעון את המשרות.'),
        )
      })
      .finally(() => {
        if (!cancelled) {
          setPending(false)
        }
      })
    return () => {
      cancelled = true
    }
  // ORIGINAL CODE BEFORE PARALLEL REQUEST OPTIMIZATION — Preserved for easy rollback if issues are discovered.
  // }, [view, submittedQuery])
  }, [submittedQuery])


  function onSearch(event: FormEvent) {
    event.preventDefault()
    setSubmittedQuery(query)
  }

  const searching = submittedQuery.trim().length > 0
  const allJobs = jobs ?? []
  const matches = (job: CandidateJob, skip?: 'region' | 'topic' | 'work') =>
    (skip === 'region' || region === ALL || jobRegions(job).includes(region)) &&
    (skip === 'topic' || topic === ALL || jobTopics(job).includes(topic)) &&
    (skip === 'work' || workModel === ALL || jobWorkModels(job).includes(workModel))
  const visibleJobs = allJobs.filter((job) => matches(job))
  const filtering = region !== ALL || topic !== ALL || workModel !== ALL
  // Each group counts against the other active filters, so the numbers match what a click will show.
  const regionPool = allJobs.filter((job) => matches(job, 'region'))
  const topicPool = allJobs.filter((job) => matches(job, 'topic'))
  const workPool = allJobs.filter((job) => matches(job, 'work'))

  function clearFilters() {
    setRegion(ALL)
    setTopic(ALL)
    setWorkModel(ALL)
  }

  const regionOptions = countOptions(regionPool, REGION_OPTIONS, jobRegions)
  const topicOptions = countOptions(topicPool, TOPIC_OPTIONS, jobTopics)
  const workModelOptions = countOptions(workPool, WORK_MODEL_OPTIONS, jobWorkModels)

  return {
    view,
    query,
    setQuery,
    jobs,
    error,
    pending,
    region,
    setRegion,
    topic,
    setTopic,
    workModel,
    setWorkModel,
    onLogout: logoutAndGoToLogin,
    onSearch,
    searching,
    allJobs,
    visibleJobs,
    filtering,
    regionPool,
    topicPool,
    workPool,
    regionOptions,
    topicOptions,
    workModelOptions,
    clearFilters,
  }
}
