/**
 * Shared filter types and helpers for FilterChips.
 */

export type FilterOption = {
  value: string
  label: string
  count: number
}

export const ALL = 'all'

/** Count how many items fall under each option, given a function returning an item's values. */
export function countOptions<T>(
  items: T[],
  options: { value: string; label: string }[],
  valuesOf: (item: T) => string[],
): FilterOption[] {
  return options.map((option) => ({
    ...option,
    count: items.filter((item) => valuesOf(item).includes(option.value)).length,
  }))
}
