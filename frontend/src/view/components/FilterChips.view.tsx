/**
 * Single-select chip group with counts. Options with zero matches are hidden.
 */

import { ALL, type FilterOption } from '../../model/filterOptionCounts.model'

type FilterChipsProps = {
  label: string
  options: FilterOption[]
  value: string
  total: number
  onChange: (value: string) => void
}

export function FilterChips({ label, options, value, total, onChange }: FilterChipsProps) {
  const visible = options.filter((option) => option.count > 0 || option.value === value)
  if (visible.length < 2 && value === ALL) {
    return null
  }
  const chips = [{ value: ALL, label: 'הכול', count: total }, ...visible]
  return (
    <div className="filter-group" role="group" aria-label={label}>
      <span className="filter-label">{label}</span>
      <div className="filter-chips">
        {chips.map((chip) => (
          <button
            key={chip.value}
            type="button"
            className={chip.value === value ? 'filter-chip is-active' : 'filter-chip'}
            aria-pressed={chip.value === value}
            onClick={() => onChange(chip.value)}
          >
            {chip.label}
            <span className="filter-count">{chip.count}</span>
          </button>
        ))}
      </div>
    </div>
  )
}
