/**
 * Loads the Candidate's current CV and saves, replaces, deletes it, and updates GitHub consent.
 */

import { useEffect, useRef, useState, type FormEvent } from 'react'
import {
  ApiError,
  getCandidateDashboard,
  type DashboardView,
} from '../../model/auth/authAndDashboardApi.model'
import {
  deleteCurrentCv,
  getCurrentCv,
  getCurrentCvFileUrl,
  saveCvFile,
  saveCvText,
  updateGithubAnalysisConsent,
  type CandidateCv,
} from '../../model/cvs/candidateCvApi.model'
import { confirmDialog } from '../../view/components/ConfirmDialog.view'
import { hebrewError } from '../../view/hebrewLabels.view'
import { navigate } from '../navigateToPath.controller'
import { logoutAndGoToLogin } from '../session.controller'

export function useCandidateCvController() {
  const [view, setView] = useState<DashboardView | null>(null)
  const [cv, setCv] = useState<CandidateCv | null>(null)
  const [loaded, setLoaded] = useState(false)
  const [text, setText] = useState('')
  const [file, setFile] = useState<File | null>(null)
  const [githubConsent, setGithubConsent] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [pending, setPending] = useState(false)
  const replaceInput = useRef<HTMLInputElement>(null)

  useEffect(() => {
    let cancelled = false
    Promise.all([getCandidateDashboard(), getCurrentCv()])
      .then(([dashboard, current]) => {
        if (cancelled) {
          return
        }
        setView(dashboard)
        setCv(current)
        setGithubConsent(current?.github_analysis_consent ?? false)
        setLoaded(true)
      })
      .catch((err) => {
        if (cancelled) {
          return
        }
        if (err instanceof ApiError && (err.status === 401 || err.status === 403)) {
          navigate('/login')
          return
        }
        setError(hebrewError(err, 'לא ניתן לטעון את קורות החיים.'))
        setLoaded(true)
      })
    return () => {
      cancelled = true
    }
  }, [])


  async function onSaveFile(event: FormEvent) {
    event.preventDefault()
    if (file === null) {
      setError('יש לבחור קובץ PDF או DOCX.')
      return
    }
    await uploadFile(file)
  }

  async function onReplaceFileChosen(chosen: File | null) {
    if (replaceInput.current) {
      replaceInput.current.value = ''
    }
    if (chosen !== null) {
      await uploadFile(chosen)
    }
  }

  async function onViewFile() {
    setError('')
    // Open the tab during the click, so popup blockers allow it, then point it at the signed URL.
    const tab = window.open('', '_blank')
    try {
      const url = await getCurrentCvFileUrl()
      if (tab) {
        tab.opener = null
        tab.location.href = url
      } else {
        window.location.href = url
      }
    } catch (err) {
      tab?.close()
      setError(hebrewError(err, 'לא ניתן לפתוח את קובץ קורות החיים.'))
    }
  }

  async function uploadFile(chosen: File) {
    setError('')
    setNotice('')
    setPending(true)
    try {
      const saved = await saveCvFile(chosen, githubConsent)
      setCv(saved)
      setFile(null)
      setGithubConsent(saved.github_analysis_consent)
      setNotice(cv ? 'קורות החיים עודכנו.' : 'קורות החיים נשמרו.')
    } catch (err) {
      setError(hebrewError(err, 'לא ניתן לשמור את הקובץ.'))
    } finally {
      setPending(false)
    }
  }

  async function onSaveText(event: FormEvent) {
    event.preventDefault()
    setError('')
    setNotice('')
    setPending(true)
    try {
      const saved = await saveCvText(text, githubConsent)
      setCv(saved)
      setText('')
      setGithubConsent(saved.github_analysis_consent)
      setNotice(cv ? 'קורות החיים עודכנו.' : 'קורות החיים נשמרו.')
    } catch (err) {
      setError(hebrewError(err, 'לא ניתן לשמור את הטקסט.'))
    } finally {
      setPending(false)
    }
  }

  async function onGithubConsentChange(checked: boolean) {
    setGithubConsent(checked)
    if (cv === null) {
      return
    }
    setError('')
    setNotice('')
    setPending(true)
    try {
      const saved = await updateGithubAnalysisConsent(checked)
      setCv(saved)
      setGithubConsent(saved.github_analysis_consent)
    } catch (err) {
      setGithubConsent(cv.github_analysis_consent)
      setError(hebrewError(err, 'לא ניתן לעדכן את אישור ניתוח GitHub.'))
    } finally {
      setPending(false)
    }
  }

  async function onDelete() {
    if (!(await confirmDialog('למחוק את קורות החיים הנוכחיים?'))) {
      return
    }
    setError('')
    setNotice('')
    setPending(true)
    try {
      await deleteCurrentCv()
      setCv(null)
      setGithubConsent(false)
      setNotice('קורות החיים נמחקו.')
    } catch (err) {
      setError(hebrewError(err, 'לא ניתן למחוק את קורות החיים.'))
    } finally {
      setPending(false)
    }
  }

  return {
    view,
    cv,
    loaded,
    text,
    setText,
    setFile,
    githubConsent,
    error,
    notice,
    pending,
    replaceInput,
    onSaveFile,
    onReplaceFileChosen,
    onViewFile,
    onSaveText,
    onGithubConsentChange,
    onDelete,
    onLogout: logoutAndGoToLogin,
  }
}
