/**
 * Calls Candidate Application submit, list, withdraw, and snapshot endpoints.
 */

import { ApiError } from '../auth/authAndDashboardApi.model'

export type ApplicationStatus = 'submitted' | 'withdrawn' | 'accepted' | 'rejected'

export type CandidateApplication = {
  id: number
  job_id: number
  status: ApplicationStatus
  submitted_cv_source: 'file' | 'text'
  submitted_cv_original_filename: string | null
  submitted_cv_content_type: string | null
  submitted_cv_text: string
  github_analysis_consent: boolean
  github_profile_url: string | null
  submitted_cv_updated_at: string
  created_at: string
  updated_at?: string
}

export type CandidateApplicationSummary = {
  id: number
  job_id: number
  status: ApplicationStatus
  created_at: string
  updated_at: string
  submitted_cv_updated_at: string
  job_title: string
  job_location: string
  job_status: 'open' | 'closed'
}

async function parse(response: Response) {
  const body = (await response.json().catch(() => ({}))) as {
    error?: string
  } & CandidateApplication
  if (!response.ok) {
    throw new ApiError(response.status, body.error ?? 'Request failed')
  }
  return body
}

export async function getJobApplication(jobId: number) {
  const response = await fetch(`/api/candidate/jobs/${jobId}/application`, {
    credentials: 'same-origin',
  })
  if (response.status === 404) {
    return null
  }
  return parse(response)
}

export async function submitJobApplication(jobId: number) {
  const response = await fetch(`/api/candidate/jobs/${jobId}/applications`, {
    method: 'POST',
    credentials: 'same-origin',
    headers: { 'Content-Type': 'application/json' },
  })
  return parse(response)
}

export async function updateJobApplicationCv(jobId: number) {
  const response = await fetch(`/api/candidate/jobs/${jobId}/application/cv`, {
    method: 'POST',
    credentials: 'same-origin',
    headers: { 'Content-Type': 'application/json' },
  })
  return parse(response)
}

export async function listMyApplications() {
  const response = await fetch('/api/candidate/applications', {
    credentials: 'same-origin',
  })
  const body = (await response.json().catch(() => ({}))) as {
    error?: string
  } & CandidateApplicationSummary[]
  if (!response.ok) {
    throw new ApiError(response.status, body.error ?? 'Request failed')
  }
  return body as CandidateApplicationSummary[]
}

export async function withdrawApplication(applicationId: number) {
  const response = await fetch(`/api/candidate/applications/${applicationId}/withdraw`, {
    method: 'POST',
    credentials: 'same-origin',
    headers: { 'Content-Type': 'application/json' },
  })
  return parse(response)
}
