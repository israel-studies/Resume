/**
 * Updates the browser path for the Phase 3 authentication screens.
 */

export function navigate(path: string): void {
  window.history.pushState({}, '', path)
  window.dispatchEvent(new PopStateEvent('popstate'))
}
