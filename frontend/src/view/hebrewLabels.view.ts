/**
 * Maps internal API values and errors to Hebrew UI copy.
 */

import { ApiError } from '../model/auth/authAndDashboardApi.model'

const API_ERRORS: Record<string, string> = {
  'invalid credentials': 'פרטי ההתחברות שגויים.',
  'evaluation has not failed': 'ההערכה כבר אינה במצב "נכשלה". רעננו את הדף.',
  'email already exists': 'כתובת האימייל כבר רשומה במערכת.',
  'invalid email': 'כתובת האימייל אינה תקינה.',
  'password must be at least 8 characters': 'הסיסמה חייבת להכיל לפחות 8 תווים.',
  'title is required': 'יש למלא את כותרת המשרה.',
  'description is required': 'יש למלא את תיאור המשרה.',
  'requirements is required': 'יש למלא את דרישות התפקיד.',
  'location is required': 'יש למלא את מיקום המשרה.',
  'title is too long': 'כותרת המשרה ארוכה מדי.',
  'location is too long': 'מיקום המשרה ארוך מדי.',
  'job not found': 'המשרה לא נמצאה.',
  'cv not found': 'לא נמצאו קורות חיים.',
  'unsupported file type': 'סוג הקובץ אינו נתמך. יש להעלות PDF או DOCX.',
  'cv text is empty': 'יש להזין טקסט לקורות החיים.',
  'cv text is too long': 'טקסט קורות החיים ארוך מדי.',
  'document cannot be processed': 'לא ניתן לחלץ טקסט מהמסמך.',
  'file is too large': 'הקובץ גדול מדי.',
  'file or text is required': 'יש להעלות קובץ או להדביק טקסט.',
  'provide either a file or pasted text': 'יש לבחור קובץ או טקסט, לא את שניהם.',
  'cv storage failed': 'שמירת הקובץ נכשלה. נסו שוב מאוחר יותר.',
  'job is already closed': 'המשרה כבר סגורה.',
  'job is already open': 'המשרה כבר פתוחה.',
  'job is closed': 'המשרה סגורה ולא ניתן להגיש או לעדכן מועמדות.',
  'application already exists': 'כבר הגשת מועמדות למשרה זו.',
  'application not found': 'המועמדות לא נמצאה.',
  'application is not editable': 'לא ניתן לעדכן את קורות החיים במועמדות זו.',
  'application is not withdrawable': 'לא ניתן לבטל מועמדות זו.',
  'application is withdrawn': 'המועמד הסיר את מועמדותו.',
  'cv file not found': 'אין קובץ קורות חיים למועמדות זו.',
  'application is not decidable': 'כבר התקבלה החלטה על מועמדות זו, או שהמועמד הסיר אותה.',
  'invalid decision': 'ההחלטה אינה תקינה.',
  'invalid job information': 'פרטי המשרה אינם תקינים.',
  'invalid mode': 'מצב ההתחברות אינו תקין.',
  unauthenticated: 'יש להתחבר מחדש.',
  forbidden: 'אין הרשאה לבצע פעולה זו.',
  'Request failed': 'הבקשה נכשלה.',
}

export function hebrewMode(mode: string): string {
  return mode === 'recruiter' ? 'מגייס' : 'מועמד'
}

export function hebrewStatus(status: string): string {
  return status === 'closed' ? 'סגורה' : 'פתוחה'
}

export function hebrewApplicationStatus(status: string): string {
  if (status === 'accepted') {
    return 'התקבלה'
  }
  if (status === 'rejected') {
    return 'נדחתה'
  }
  if (status === 'withdrawn') {
    return 'בוטלה על ידך'
  }
  return 'הוגשה'
}

export function hebrewRecruiterApplicationStatus(status: string): string {
  if (status === 'withdrawn') {
    return 'המועמד הסיר את מועמדותו'
  }
  return hebrewApplicationStatus(status)
}

export function hebrewAiEvaluationStatus(status: string): string {
  if (status === 'pending') {
    return 'ממתינה להערכה'
  }
  if (status === 'processing') {
    return 'ההערכה בתהליך'
  }
  if (status === 'completed') {
    return 'הושלמה'
  }
  if (status === 'failed') {
    return 'ההערכה נכשלה'
  }
  if (status === 'cancelled') {
    return 'ההערכה בוטלה'
  }
  return 'לא ידוע'
}

export function hebrewEvidenceSource(source: string): string {
  if (source === 'cv') {
    return 'קורות החיים'
  }
  if (source === 'internet_search') {
    return 'חיפוש באינטרנט'
  }
  if (source === 'github_mcp') {
    return 'GitHub'
  }
  if (source === 'model') {
    return 'מודל ה-AI'
  }
  return 'מקור אחר'
}

export function hebrewGithubAnalysisStatus(
  consent: boolean,
  profileUrl: string | null,
): string {
  if (!consent) {
    return 'ניתוח GitHub לא אושר'
  }
  if (!profileUrl) {
    return 'האישור ניתן, אך לא נמצא קישור לפרופיל GitHub בקורות החיים, ולכן ניתוח GitHub דולג'
  }
  return `האישור ניתן עבור ${profileUrl}`
}

export function hebrewDate(value: string): string {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) {
    return ''
  }
  return date.toLocaleDateString('he-IL', { day: 'numeric', month: 'long', year: 'numeric' })
}

export function hebrewError(error: unknown, fallback: string): string {
  if (error instanceof ApiError && API_ERRORS[error.message]) {
    return API_ERRORS[error.message]
  }
  if (error instanceof Error && API_ERRORS[error.message]) {
    return API_ERRORS[error.message]
  }
  return fallback
}
