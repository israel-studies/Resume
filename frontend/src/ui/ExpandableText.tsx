/**
 * Long read-only text (CV, job description) shown as a short preview with a toggle.
 * The toggle appears only when the text overflows the preview height.
 */

import { useLayoutEffect, useRef, useState } from 'react'

export function ExpandableText({ text }: { text: string }) {
  const ref = useRef<HTMLParagraphElement>(null)
  const [expanded, setExpanded] = useState(false)
  const [overflows, setOverflows] = useState(false)

  useLayoutEffect(() => {
    const element = ref.current
    if (element && !expanded) {
      setOverflows(element.scrollHeight > element.clientHeight + 1)
    }
  }, [text, expanded])

  const collapsed = overflows && !expanded

  return (
    <div className="expandable-text">
      <p
        ref={ref}
        className={expanded ? 'body-copy' : 'body-copy is-collapsed'}
        data-faded={collapsed ? 'true' : undefined}
      >
        {text}
      </p>
      {overflows ? (
        <button
          type="button"
          className="text-button expandable-toggle"
          aria-expanded={expanded}
          onClick={() => setExpanded((value) => !value)}
        >
          {expanded ? 'הצג פחות' : 'הצג הכול'}
        </button>
      ) : null}
    </div>
  )
}
