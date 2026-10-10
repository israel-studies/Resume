/**
 * Calls Candidate Application endpoints through the Vite /api proxy.
 */

import { ApiError } from '../auth/authApi'

export type ApplicationStatus = 'submitted' | 'accepted' | 'rejected'

export type CandidateApplication = {
  id: number
  job_id: number
  status: ApplicationStatus
  submitted_cv_source: 'file' | 'text'
  submitted_cv_original_filename: string | null
  submitted_cv_content_type: string | null
  submitted_cv_text: string
  submitted_cv_updated_at: string
  created_at: string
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
