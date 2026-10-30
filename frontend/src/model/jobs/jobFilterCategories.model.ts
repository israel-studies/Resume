/**
 * Derives filterable facets (region, topic, work model) from a Job's free-text fields.
 * Jobs store location and title as free text, so facets are matched by keywords.
 */

type Facet = { value: string; label: string; pattern: RegExp }

const REGIONS: Facet[] = [
  {
    value: 'center',
    label: 'מרכז',
    pattern: /תל אביב|תל-אביב|רמת גן|גבעתיים|בני ברק|פתח תקו|חולון|בת ים|ראשון לציון|רחובות|נס ציונה|לוד|רמלה|אור יהודה|יהוד|tel aviv/i,
  },
  { value: 'sharon', label: 'שרון', pattern: /הרצליה|רעננה|כפר סבא|הוד השרון|נתניה|רמת השרון|כפר יונה/i },
  { value: 'jerusalem', label: 'ירושלים והסביבה', pattern: /ירושלים|מודיעין|בית שמש|מבשרת|jerusalem/i },
  { value: 'north', label: 'צפון', pattern: /חיפה|יקנעם|נצרת|כרמיאל|עכו|נהריה|טבריה|עפולה|קריית שמונה|haifa/i },
  { value: 'south', label: 'דרום', pattern: /באר שבע|אשדוד|אשקלון|קריית גת|אילת|דימונה/i },
]

const TOPICS: Facet[] = [
  { value: 'backend', label: 'Backend', pattern: /back-?end|בקאנד|\.net|c#/i },
  { value: 'frontend', label: 'Frontend', pattern: /front-?end|פרונט/i },
  { value: 'fullstack', label: 'Full Stack', pattern: /full[\s-]?stack|פול סטאק/i },
  { value: 'mobile', label: 'Mobile', pattern: /mobile|מובייל|react native|ios|android/i },
  { value: 'devops', label: 'DevOps ותשתיות', pattern: /devops|sre|תשתיות|cloud/i },
  { value: 'data', label: 'דאטה ו-AI', pattern: /data|דאטה|למידת מכונה|machine learning|\bml\b|\bai\b/i },
  { value: 'qa', label: 'QA ואוטומציה', pattern: /\bqa\b|אוטומציה|בודק|automation/i },
  { value: 'management', label: 'ניהול ומוצר', pattern: /ראש צוות|מנהל|מוצר|team lead|product/i },
]

const WORK_MODELS: Facet[] = [
  { value: 'hybrid', label: 'היברידי', pattern: /היברידי|hybrid/i },
  { value: 'remote', label: 'מרחוק', pattern: /מרחוק|remote|מהבית/i },
]

export const OTHER = 'other'

function match(facets: Facet[], text: string, fallback: string | null): string[] {
  const found = facets.filter((facet) => facet.pattern.test(text)).map((facet) => facet.value)
  return found.length || fallback === null ? found : [fallback]
}

function options(facets: Facet[], otherLabel: string | null) {
  const base = facets.map(({ value, label }) => ({ value, label }))
  return otherLabel ? [...base, { value: OTHER, label: otherLabel }] : base
}

export const REGION_OPTIONS = options(REGIONS, 'אחר')
export const TOPIC_OPTIONS = options(TOPICS, 'אחר')
export const WORK_MODEL_OPTIONS = options(WORK_MODELS, null)

export function jobRegions(job: { location: string }): string[] {
  return match(REGIONS, job.location, OTHER)
}

export function jobTopics(job: { title: string }): string[] {
  return match(TOPICS, job.title, OTHER)
}

export function jobWorkModels(job: { location: string }): string[] {
  return match(WORK_MODELS, job.location, null)
}
