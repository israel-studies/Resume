/**
 * Calls Candidate current-CV endpoints through the Vite /api proxy.
 */

import { ApiError } from '../auth/authAndDashboardApi.model'

export type CvSource = 'file' | 'text'

export type CandidateCv = {
  id: number
  source: CvSource
  original_filename: string | null
  content_type: string | null
  extracted_text: string
  github_analysis_consent: boolean
  created_at: string
  updated_at: string
}

async function parse(response: Response) {
  const body = (await response.json().catch(() => ({}))) as {
    error?: string
  } & CandidateCv
  if (!response.ok) {
    throw new ApiError(response.status, body.error ?? 'Request failed')
  }
  return body
}

export async function getCurrentCv() {
  const response = await fetch('/api/candidate/cv', { credentials: 'same-origin' })
  if (response.status === 404) {
    return null
  }
  return parse(response)
}

export async function saveCvFile(file: File, githubAnalysisConsent = false) {
  const data = new FormData()
  data.append('file', file)
  data.append('github_analysis_consent', githubAnalysisConsent ? 'true' : 'false')
  const response = await fetch('/api/candidate/cv', {
    method: 'PUT',
    credentials: 'same-origin',
    body: data,
  })
  return parse(response)
}

export async function saveCvText(text: string, githubAnalysisConsent = false) {
  const response = await fetch('/api/candidate/cv', {
    method: 'PUT',
    credentials: 'same-origin',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text, github_analysis_consent: githubAnalysisConsent }),
  })
  return parse(response)
}

export async function updateGithubAnalysisConsent(githubAnalysisConsent: boolean) {
  const response = await fetch('/api/candidate/cv/github-consent', {
    method: 'PUT',
    credentials: 'same-origin',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ github_analysis_consent: githubAnalysisConsent }),
  })
  return parse(response)
}

export async function getCurrentCvFileUrl() {
  const response = await fetch('/api/candidate/cv/file', { credentials: 'same-origin' })
  const body = (await response.json().catch(() => ({}))) as { error?: string; url?: string }
  if (!response.ok || !body.url) {
    throw new ApiError(response.status, body.error ?? 'Request failed')
  }
  return body.url
}

export async function deleteCurrentCv() {
  const response = await fetch('/api/candidate/cv', {
    method: 'DELETE',
    credentials: 'same-origin',
  })
  if (!response.ok) {
    const body = (await response.json().catch(() => ({}))) as { error?: string }
    throw new ApiError(response.status, body.error ?? 'Request failed')
  }
}
