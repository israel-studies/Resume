/**
 * Calls Recruiter applicant list, Application details (with advisory AI evaluation),
 * the final accept/reject decision, and CV-file endpoints.
 */

import { ApiError } from '../auth/authAndDashboardApi.model'
import type { ApplicationStatus } from './candidateApplicationsApi.model'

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

export type AiEvaluationStatus = 'pending' | 'processing' | 'completed' | 'failed' | 'cancelled'

export type AiEvaluationEvidence = {
  source: 'cv' | 'internet_search' | 'github_mcp' | 'model' | 'other'
  title: string | null
  text: string | null
  note: string | null
  url: string | null
}

export type RecruiterAiEvaluation = {
  status: AiEvaluationStatus
  snapshot_version: number
  score: number | null
  summary: string | null
  strengths: string[]
  gaps: string[]
  evidence: AiEvaluationEvidence[]
  github_analysis: 'not_consented' | 'no_profile' | 'used' | 'no_findings' | null
  updated_at: string | null
  advisory: true
}

export type RecruiterApplicationDetail = RecruiterApplicationSummary & {
  job_title: string
  job_location: string
  job_status: 'open' | 'closed'
  submitted_cv_text?: string
  ai_evaluation: RecruiterAiEvaluation | null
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

export type RecruiterDecision = 'accepted' | 'rejected'

export async function decideApplication(applicationId: number, status: RecruiterDecision) {
  const response = await fetch(`/api/recruiter/applications/${applicationId}/status`, {
    method: 'POST',
    credentials: 'same-origin',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ status }),
  })
  return parse<RecruiterApplicationDetail>(response)
}

export async function retryAiEvaluation(applicationId: number) {
  const response = await fetch(`/api/recruiter/applications/${applicationId}/evaluation/retry`, {
    method: 'POST',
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
