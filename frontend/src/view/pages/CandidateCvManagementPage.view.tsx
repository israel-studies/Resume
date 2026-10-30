/**
 * Candidate current-CV screen: upload, paste, view, replace, delete, and GitHub consent.
 */

import { useCandidateCvController } from '../../controller/pages/CandidateCvManagementPage.controller'
import { AppShell } from '../components/SidebarLayout.view'
import { ExpandableText } from '../components/ExpandableTextPreview.view'
import { hebrewDate } from '../hebrewLabels.view'

export function CandidateCvPage() {
  const {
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
    onLogout,
  } = useCandidateCvController()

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
