/**
 * Calls Candidate open-Job discovery endpoints through the Vite /api proxy.
 */

import { ApiError } from '../auth/authAndDashboardApi.model'

export type CandidateJob = {
  id: number
  title: string
  description: string
  requirements: string
  location: string
  status: 'open' | 'closed'
  created_at: string
  updated_at: string
}

async function request<T>(path: string): Promise<T> {
  const response = await fetch(path, {
    credentials: 'same-origin',
    headers: {
      'Content-Type': 'application/json',
    },
  })
  const body = (await response.json().catch(() => ({}))) as {
    error?: string
  } & T
  if (!response.ok) {
    throw new ApiError(response.status, body.error ?? 'Request failed')
  }
  return body
}

export function searchOpenJobs(query: string) {
  const params = new URLSearchParams()
  const term = query.trim()
  if (term) {
    params.set('q', term)
  }
  const suffix = params.toString()
  return request<CandidateJob[]>(`/api/candidate/jobs${suffix ? `?${suffix}` : ''}`)
}

export function getOpenJob(jobId: number) {
  return request<CandidateJob>(`/api/candidate/jobs/${jobId}`)
}
