/**
 * Displays a Job status as a Hebrew badge without changing API values.
 */

import { hebrewStatus } from '../hebrewLabels.view'

type StatusBadgeProps = {
  status: string
}

export function StatusBadge({ status }: StatusBadgeProps) {
  const closed = status === 'closed'
  return (
    <span className={closed ? 'status-badge is-closed' : 'status-badge is-open'}>
      {hebrewStatus(status)}
    </span>
  )
}
