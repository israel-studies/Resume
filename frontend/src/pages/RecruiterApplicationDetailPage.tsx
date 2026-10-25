/**
 * Recruiter details for one owned-Job Application, its submitted CV snapshot,
 * the read-only advisory AI evaluation, and the final accept/reject decision.
 */

import { useEffect, useRef, useState } from 'react'
import {
  decideApplication,
  getApplicationCvFileUrl,
  getRecruiterApplication,
  retryAiEvaluation,
  type RecruiterAiEvaluation,
  type RecruiterApplicationDetail,
  type RecruiterDecision,
} from '../applications/recruiterApplicationsApi'
import { ApiError, getRecruiterDashboard, logoutAccount } from '../auth/authApi'
import { navigate } from '../navigation'
import { AppShell } from '../ui/AppShell'
import { ExpandableText } from '../ui/ExpandableText'
import {
  hebrewAiEvaluationStatus,
  hebrewDate,
  hebrewError,
  hebrewEvidenceSource,
  hebrewRecruiterApplicationStatus,
} from '../ui/displayLabels'
import { StatusBadge } from '../ui/StatusBadge'

type RecruiterApplicationDetailPageProps = {
  applicationId: number
}

export function RecruiterApplicationDetailPage({
  applicationId,
}: RecruiterApplicationDetailPageProps) {
  const [email, setEmail] = useState('')
  const [application, setApplication] = useState<RecruiterApplicationDetail | null>(null)
  const [error, setError] = useState('')
  const [pending, setPending] = useState(false)
  const [deciding, setDeciding] = useState(false)
  const [retryError, setRetryError] = useState('')
  const decidingRef = useRef(false)

  useEffect(() => {
    let cancelled = false
    Promise.all([getRecruiterDashboard(), getRecruiterApplication(applicationId)])
      .then(([dashboard, detail]) => {
        if (cancelled) {
          return
        }
        setEmail(dashboard.email)
        setApplication(detail)
      })
      .catch((err) => {
        if (cancelled) {
          return
        }
        if (err instanceof ApiError && (err.status === 401 || err.status === 403 || err.status === 404)) {
          navigate('/recruiter')
          return
        }
        setError(hebrewError(err, 'לא ניתן לטעון את פרטי המועמד.'))
      })
    return () => {
      cancelled = true
    }
  }, [applicationId])

  async function onLogout() {
    await logoutAccount().catch(() => undefined)
    navigate('/login')
  }

  async function onOpenFile() {
    setError('')
    setPending(true)
    try {
      const access = await getApplicationCvFileUrl(applicationId)
      window.open(access.url, '_blank', 'noopener,noreferrer')
    } catch (err) {
      setError(hebrewError(err, 'לא ניתן לפתוח את קובץ קורות החיים.'))
    } finally {
      setPending(false)
    }
  }

  async function onRetryEvaluation() {
    setRetryError('')
    setPending(true)
    try {
      setApplication(await retryAiEvaluation(applicationId))
    } catch (err) {
      setRetryError(hebrewError(err, 'לא ניתן לשלוח את ההערכה מחדש. נסו שוב מאוחר יותר.'))
    } finally {
      setPending(false)
    }
  }

  async function onDecide(status: RecruiterDecision) {
    if (decidingRef.current) {
      return
    }
    const question =
      status === 'accepted' ? 'לאשר את קבלת המועמדות? ההחלטה סופית.' : 'לאשר את דחיית המועמדות? ההחלטה סופית.'
    if (!window.confirm(question)) {
      return
    }
    decidingRef.current = true
    setDeciding(true)
    setError('')
    try {
      setApplication(await decideApplication(applicationId, status))
    } catch (err) {
      setError(hebrewError(err, 'לא ניתן לשמור את ההחלטה. נסו שוב.'))
      if (err instanceof ApiError && err.status === 409) {
        const current = await getRecruiterApplication(applicationId).catch(() => null)
        if (current) {
          setApplication(current)
        }
      }
    } finally {
      decidingRef.current = false
      setDeciding(false)
    }
  }

  if (error && application === null) {
    return (
      <main className="page-message">
        <p className="form-error" role="alert">{error}</p>
      </main>
    )
  }

  if (application === null) {
    return (
      <AppShell mode="recruiter" email={email} current={'jobs'} onLogout={onLogout}>
        <p className="muted">טוען…</p>
      </AppShell>
    )
  }

  const withdrawn = application.status === 'withdrawn'

  return (
    <AppShell mode="recruiter" email={email} current="jobs" onLogout={onLogout}>
      <header className="page-header">
        <div>
          <StatusBadge status={application.job_status} />
          <h1>{application.job_title}</h1>
          <p>
            מועמד: <span dir="ltr">{application.candidate_email}</span>
            {` · ${hebrewRecruiterApplicationStatus(application.status)}`}
          </p>
        </div>
        <button
          type="button"
          className="secondary-button"
          onClick={() => navigate(`/recruiter/jobs/${application.job_id}/applicants`)}
        >
          חזרה למועמדים
        </button>
      </header>
      {error ? <p className="form-error" role="alert">{error}</p> : null}
      <section className={withdrawn ? 'content-card is-inactive' : 'content-card'}>
        <h2>פרטי המועמדות</h2>
        <p>אימייל: <span dir="ltr">{application.candidate_email}</span></p>
        <p>סטטוס: {hebrewRecruiterApplicationStatus(application.status)}</p>
        <p className="muted">
          הוגשה: {hebrewDate(application.created_at)}
          {hebrewDate(application.submitted_cv_updated_at)
            ? ` · קורות החיים במועמדות עודכנו: ${hebrewDate(application.submitted_cv_updated_at)}`
            : ''}
        </p>
        <p>משרה: {application.job_title} · {application.job_location}</p>
      </section>
      {withdrawn ? (
        <section className="content-card is-inactive">
          <h2>קורות החיים</h2>
          <p>המועמד הסיר את מועמדותו. אין גישה לתוכן קורות החיים שהוגשו.</p>
        </section>
      ) : (
        <section className="content-card">
          <h2>קורות החיים שהוגשו</h2>
          <p>
            מקור: {application.submitted_cv_source === 'file' ? 'קובץ' : 'טקסט'}
            {application.submitted_cv_original_filename
              ? ` · ${application.submitted_cv_original_filename}`
              : ''}
          </p>
          <ExpandableText text={application.submitted_cv_text ?? ''} />
          {application.has_file ? (
            <div className="button-row">
              <button type="button" onClick={onOpenFile} disabled={pending}>
                פתיחת קובץ קורות החיים
              </button>
            </div>
          ) : null}
        </section>
      )}
      <AiEvaluationSection
        evaluation={application.ai_evaluation}
        withdrawn={withdrawn}
        retrying={pending}
        retryError={retryError}
        onRetry={onRetryEvaluation}
      />
      {withdrawn ? null : (
        <section className="content-card">
          <h2>החלטת גיוס</h2>
          {application.status === 'submitted' ? (
            <>
              <p className="muted">ההחלטה סופית ואינה ניתנת לשינוי לאחר השמירה.</p>
              <div className="button-row">
                <button type="button" onClick={() => onDecide('accepted')} disabled={deciding}>
                  {deciding ? 'שומר…' : 'קבלת המועמדות'}
                </button>
                <button
                  type="button"
                  className="secondary-button"
                  onClick={() => onDecide('rejected')}
                  disabled={deciding}
                >
                  {deciding ? 'שומר…' : 'דחיית המועמדות'}
                </button>
              </div>
            </>
          ) : (
            <p>ההחלטה: {hebrewRecruiterApplicationStatus(application.status)}</p>
          )}
        </section>
      )}
    </AppShell>
  )
}

const EVALUATION_STATE_MESSAGES: Record<string, string> = {
  pending: 'המועמדות ממתינה להערכת AI.',
  processing: 'הערכת ה-AI מתבצעת כעת. רעננו את הדף מאוחר יותר.',
  failed: 'לא ניתן היה להשלים את הערכת ה-AI.',
  cancelled: 'הערכת ה-AI בוטלה.',
}

function AiEvaluationSection({
  evaluation,
  withdrawn,
  retrying,
  retryError,
  onRetry,
}: {
  evaluation: RecruiterAiEvaluation | null
  withdrawn: boolean
  retrying: boolean
  retryError: string
  onRetry: () => void
}) {
  return (
    <section className={withdrawn ? 'content-card is-inactive' : 'content-card'}>
      <h2>הערכת AI</h2>
      <p className="muted">
        הערכת ה-AI היא המלצה בלבד. ההחלטה הסופית על המועמדות מתקבלת על ידי המגייס.
      </p>
      {withdrawn ? (
        <p>המועמד הסיר את מועמדותו. הערכת ה-AI אינה זמינה.</p>
      ) : evaluation === null ? (
        <p>אין עדיין הערכת AI למועמדות זו.</p>
      ) : (
        <>
          <p>סטטוס: {hebrewAiEvaluationStatus(evaluation.status)}</p>
          {evaluation.status === 'completed' ? (
            <CompletedEvaluation evaluation={evaluation} />
          ) : (
            <p>{EVALUATION_STATE_MESSAGES[evaluation.status] ?? 'מצב ההערכה אינו ידוע.'}</p>
          )}
          {evaluation.status === 'failed' ? (
            <>
            {retryError ? (
              <p className="form-error" role="alert">
                {retryError}
              </p>
            ) : null}
            <div className="button-row">
              <button type="button" onClick={onRetry} disabled={retrying}>
                {retrying ? 'שולח…' : 'הערכה מחדש'}
              </button>
            </div>
            </>
          ) : null}
        </>
      )}
    </section>
  )
}

function CompletedEvaluation({ evaluation }: { evaluation: RecruiterAiEvaluation }) {
  return (
    <>
      <p>
        ציון התאמה:{' '}
        {evaluation.score === null ? (
          'לא סופק ציון'
        ) : (
          <bdi dir="ltr">{`${Math.round(evaluation.score)} / 100`}</bdi>
        )}
      </p>
      {evaluation.summary ? (
        <p className="body-copy">
          <bdi>{evaluation.summary}</bdi>
        </p>
      ) : null}
      <h3>חוזקות</h3>
      {evaluation.strengths.length ? (
        <ul>
          {evaluation.strengths.map((item, index) => (
            <li key={index}>
              <bdi>{item}</bdi>
            </li>
          ))}
        </ul>
      ) : (
        <p className="muted">לא צוינו.</p>
      )}
      <h3>פערים</h3>
      {evaluation.gaps.length ? (
        <ul>
          {evaluation.gaps.map((item, index) => (
            <li key={index}>
              <bdi>{item}</bdi>
            </li>
          ))}
        </ul>
      ) : (
        <p className="muted">לא צוינו.</p>
      )}
      {evaluation.evidence.length ? (
        <>
          <h3>ראיות תומכות</h3>
          <ul>
            {evaluation.evidence.map((item, index) => (
              <li key={index}>
                <strong>{hebrewEvidenceSource(item.source)}</strong>
                {item.title ? (
                  <>
                    {' · '}
                    <bdi>{item.title}</bdi>
                  </>
                ) : null}
                {item.text ? (
                  <>
                    {': '}
                    <bdi>{item.text}</bdi>
                  </>
                ) : null}
                {item.note ? (
                  <span className="muted">
                    {' ('}
                    <bdi>{item.note}</bdi>
                    {')'}
                  </span>
                ) : null}
                {item.url ? (
                  <>
                    {' '}
                    <bdi dir="ltr" className="muted">{item.url}</bdi>
                  </>
                ) : null}
              </li>
            ))}
          </ul>
        </>
      ) : null}
      {evaluation.github_analysis ? (
        <p className="muted">{GITHUB_ANALYSIS_MESSAGES[evaluation.github_analysis]}</p>
      ) : null}
    </>
  )
}

const GITHUB_ANALYSIS_MESSAGES: Record<string, string> = {
  not_consented: 'ניתוח GitHub לא בוצע: המועמד לא אישר ניתוח GitHub בעת ההגשה.',
  no_profile: 'ניתוח GitHub לא בוצע: לא נמצא בקורות החיים קישור אחד וחד-משמעי לפרופיל GitHub.',
  used: 'ההערכה כוללת ראיות מפרופיל GitHub הציבורי של המועמד.',
  no_findings: 'ניתוח GitHub אושר, אך לא התקבלו ממנו ראיות (ייתכן ש-GitHub לא היה זמין).',
}
