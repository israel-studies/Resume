/**
 * Calls recruiter Job management endpoints through the Vite /api proxy.
 */

import { ApiError } from '../auth/authAndDashboardApi.model'

export type JobStatus = 'open' | 'closed'

export type Job = {
  id: number
  owner_user_id: number
  title: string
  description: string
  requirements: string
  location: string
  status: JobStatus
  created_at: string
  updated_at: string
}

export type JobFields = {
  title: string
  description: string
  requirements: string
  location: string
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(path, {
    credentials: 'same-origin',
    headers: {
      'Content-Type': 'application/json',
      ...(options.headers ?? {}),
    },
    ...options,
  })
  const body = (await response.json().catch(() => ({}))) as {
    error?: string
  } & T
  if (!response.ok) {
    throw new ApiError(response.status, body.error ?? 'Request failed')
  }
  return body
}

export function listOwnedJobs() {
  return request<Job[]>('/api/recruiter/jobs')
}

export function createJob(fields: JobFields) {
  return request<Job>('/api/recruiter/jobs', {
    method: 'POST',
    body: JSON.stringify(fields),
  })
}

export function getOwnedJob(jobId: number) {
  return request<Job>(`/api/recruiter/jobs/${jobId}`)
}

export function updateJob(jobId: number, fields: JobFields) {
  return request<Job>(`/api/recruiter/jobs/${jobId}`, {
    method: 'PATCH',
    body: JSON.stringify(fields),
  })
}

export function closeJob(jobId: number) {
  return request<Job>(`/api/recruiter/jobs/${jobId}/close`, { method: 'POST' })
}

export function reopenJob(jobId: number) {
  return request<Job>(`/api/recruiter/jobs/${jobId}/reopen`, { method: 'POST' })
}
