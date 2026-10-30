/**
 * Calls Flask auth and dashboard endpoints through the Vite /api proxy.
 */

import type { Job } from '../jobs/recruiterJobsApi.model'

export type LoginMode = 'candidate' | 'recruiter'

export type SessionUser = {
  id: number
  email: string
  mode: LoginMode
}

export type DashboardView = {
  title: string
  email: string
  mode: LoginMode
}

export type RecruiterDashboardView = DashboardView & {
  summary: { open_jobs: number; open_job_applicants: number }
  jobs: (Job & { applicant_count: number })[]
}

export class ApiError extends Error {
  status: number

  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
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

export function registerAccount(email: string, password: string) {
  return request<{ id: number; email: string }>('/api/auth/register', {
    method: 'POST',
    body: JSON.stringify({ email, password }),
  })
}

export function loginAccount(
  email: string,
  password: string,
  mode: LoginMode,
  rememberMe: boolean,
) {
  return request<SessionUser>('/api/auth/login', {
    method: 'POST',
    body: JSON.stringify({
      email,
      password,
      mode,
      remember_me: rememberMe,
    }),
  })
}

export function switchMode(mode: LoginMode) {
  return request<SessionUser>('/api/auth/mode', {
    method: 'POST',
    body: JSON.stringify({ mode }),
  })
}

export function logoutAccount() {
  return request<{ status: string }>('/api/auth/logout', { method: 'POST' })
}

export function getCurrentUser() {
  return request<SessionUser>('/api/auth/me')
}

export function getCandidateDashboard() {
  return request<DashboardView>('/api/candidate/dashboard')
}

export function getRecruiterDashboard() {
  return request<RecruiterDashboardView>('/api/recruiter/dashboard')
}
