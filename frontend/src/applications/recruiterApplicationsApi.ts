/**
 * Calls Recruiter applicant list, Application details, and CV-file endpoints.
 */

import { ApiError } from '../auth/authApi'
import type { ApplicationStatus } from './candidateApplicationsApi'

export type RecruiterApplicationSummary = {
  id: number
  job_id: number
  status: ApplicationStatus
  created_at: string
  updated_at: string
  submitted_cv_updated_at: string
  candidate_email: string
  submitted_cv_source?: 'file' | 'text'
  submitted_cv_original_filename?: string | null
  has_file?: boolean
}

export type RecruiterApplicationDetail = RecruiterApplicationSummary & {
  job_title: string
  job_location: string
  job_status: 'open' | 'closed'
  submitted_cv_text?: string
}

async function parse<T>(response: Response): Promise<T> {
  const body = (await response.json().catch(() => ({}))) as {
    error?: string
  } & T
  if (!response.ok) {
    throw new ApiError(response.status, body.error ?? 'Request failed')
  }
  return body
}

export async function listJobApplications(jobId: number) {
  const response = await fetch(`/api/recruiter/jobs/${jobId}/applications`, {
    credentials: 'same-origin',
  })
  return parse<RecruiterApplicationSummary[]>(response)
}

export async function getRecruiterApplication(applicationId: number) {
  const response = await fetch(`/api/recruiter/applications/${applicationId}`, {
    credentials: 'same-origin',
  })
  return parse<RecruiterApplicationDetail>(response)
}

export async function getApplicationCvFileUrl(applicationId: number) {
  const response = await fetch(`/api/recruiter/applications/${applicationId}/cv-file`, {
    credentials: 'same-origin',
  })
  return parse<{ url: string; expires_in: number }>(response)
}
