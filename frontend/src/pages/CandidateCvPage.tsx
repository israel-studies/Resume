/**
 * Candidate current-CV screen: upload, paste, view, replace, delete, and GitHub consent.
 */

import { useEffect, useRef, useState, type FormEvent } from 'react'
import {
  ApiError,
  getCandidateDashboard,
  logoutAccount,
  type DashboardView,
} from '../auth/authApi'
import {
  deleteCurrentCv,
  getCurrentCv,
  getCurrentCvFileUrl,
  saveCvFile,
  saveCvText,
  updateGithubAnalysisConsent,
  type CandidateCv,
} from '../cvs/candidateCvApi'
import { navigate } from '../navigation'
import { AppShell } from '../ui/AppShell'
import { ExpandableText } from '../ui/ExpandableText'
import { hebrewDate, hebrewError } from '../ui/displayLabels'

export function CandidateCvPage() {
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

  async function onLogout() {
    await logoutAccount().catch(() => undefined)
    navigate('/login')
  }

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
    if (!window.confirm('למחוק את קורות החיים הנוכחיים?')) {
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

  if (view === null && error) {
    return (
      <main className="page-message">
        <p className="form-error" role="alert">{error}</p>
      </main>
    )
  }

  if (view === null || !loaded) {
    return (
      <AppShell mode="candidate" email={''} current={'cv'} onLogout={onLogout}>
        <p className="muted">טוען…</p>
      </AppShell>
    )
  }

  return (
    <AppShell mode="candidate" email={view.email} current="cv" onLogout={onLogout}>
      <header className="page-header">
        <div>
          <h1>קורות החיים שלי</h1>
          <p>שמרו קובץ PDF או DOCX, או הדביקו טקסט. נשמר עותק נוכחי אחד בלבד.</p>
        </div>
      </header>

      {error ? <p className="form-error" role="alert">{error}</p> : null}
      {notice ? <p className="form-success" role="status">{notice}</p> : null}

      {cv ? (
        <section className="content-card">
          <h2>קורות החיים הנוכחיים</h2>
          <p>
            מקור: {cv.source === 'file' ? 'קובץ' : 'טקסט'}
            {cv.original_filename ? ` · ${cv.original_filename}` : ''}
          </p>
          <p className="muted">
            עודכן לאחרונה: {hebrewDate(cv.updated_at) || hebrewDate(cv.created_at)}
          </p>
          <ExpandableText text={cv.extracted_text} />
          <p>
            אישור ניתוח GitHub: {cv.github_analysis_consent ? 'ניתן' : 'לא ניתן'}
          </p>
          <div className="button-row">
            {cv.source === 'file' ? (
              <button type="button" onClick={onViewFile} disabled={pending}>
                צפייה בקובץ
              </button>
            ) : null}
            <button
              type="button"
              className="secondary-button"
              onClick={() => replaceInput.current?.click()}
              disabled={pending}
            >
              {pending ? 'שומר…' : 'החלפת קובץ'}
            </button>
            <button type="button" className="danger-button" onClick={onDelete} disabled={pending}>
              מחיקה
            </button>
            <input
              ref={replaceInput}
              type="file"
              hidden
              aria-label="בחירת קובץ חדש להחלפת קורות החיים"
              accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
              onChange={(event) => onReplaceFileChosen(event.target.files?.[0] ?? null)}
            />
          </div>
        </section>
      ) : (
        <section className="empty-state">
          <h2>אין קורות חיים עדיין</h2>
          <p>העלו קובץ או הדביקו טקסט כדי לשמור את קורות החיים הנוכחיים.</p>
        </section>
      )}

      <section className="content-card" lang="he" dir="rtl">
        <h2>ניתוח GitHub ציבורי</h2>
        <p id="github-analysis-disclosure">
          כאשר קורות החיים כוללים קישור לפרופיל GitHub, המערכת יכולה לבדוק מידע ציבורי על הפרויקטים שלך לצורך הערכת ההתאמה למשרה. הבדיקה תתבצע רק באישורך, ולא תכלול מאגרים פרטיים או הרצת קוד. היעדר קישור GitHub או אי-מתן אישור לא יפגעו בעצם הגשת המועמדות.
        </p>
        <label className="choice github-consent" htmlFor="github-analysis-consent">
          <input
            id="github-analysis-consent"
            name="github_analysis_consent"
            type="checkbox"
            checked={githubConsent}
            aria-describedby="github-analysis-disclosure"
            disabled={pending}
            onChange={(event) => onGithubConsentChange(event.target.checked)}
          />
          אני מאשר/ת ניתוח של מידע ציבורי מפרופיל GitHub שמופיע בקורות החיים שלי.
        </label>
        <p className="muted">
          יש לכלול בקורות החיים קישור אחד לפרופיל, למשל{' '}
          <bdi dir="ltr">github.com/username</bdi>. האישור חל על הגשות חדשות. למועמדות
          שכבר הוגשה, יש ללחוץ על &quot;עדכון קורות החיים במועמדות&quot; בדף המשרה.
        </p>
      </section>

      {cv ? null : (
      <section className="content-card">
        <h2>העלאת קובץ</h2>
        <form onSubmit={onSaveFile}>
          <label htmlFor="cv-file">קובץ PDF או DOCX</label>
          <input
            id="cv-file"
            name="file"
            type="file"
            accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            onChange={(event) => setFile(event.target.files?.[0] ?? null)}
          />
          <div className="button-row">
            <button type="submit" disabled={pending}>
              שמירת הקובץ
            </button>
          </div>
        </form>
      </section>
      )}

      <section className="content-card">
        <h2>{cv ? 'החלפה מטקסט' : 'הדבקת טקסט'}</h2>
        <form onSubmit={onSaveText}>
          <label htmlFor="cv-text">טקסט קורות החיים</label>
          <textarea
            id="cv-text"
            name="text"
            rows={8}
            value={text}
            onChange={(event) => setText(event.target.value)}
            placeholder="הדביקו כאן את קורות החיים..."
          />
          <div className="button-row">
            <button type="submit" disabled={pending}>
              {cv ? 'החלפת הטקסט' : 'שמירת הטקסט'}
            </button>
          </div>
        </form>
      </section>
    </AppShell>
  )
}
