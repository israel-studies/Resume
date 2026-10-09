/**
 * Maps internal API values and errors to Hebrew UI copy.
 */

import { ApiError } from '../auth/authApi'

const API_ERRORS: Record<string, string> = {
  'invalid credentials': 'פרטי ההתחברות שגויים.',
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
  'job is already closed': 'המשרה כבר סגורה.',
  'job is already open': 'המשרה כבר פתוחה.',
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
