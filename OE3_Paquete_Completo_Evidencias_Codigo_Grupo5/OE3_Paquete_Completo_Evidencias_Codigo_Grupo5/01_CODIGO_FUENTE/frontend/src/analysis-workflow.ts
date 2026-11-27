// Browser handoff contains only the case ID and a one-shot action marker.
// Server-side claim and persistent budget remain authoritative.
const memory = new Map<string, string>()
const key = (id: string) => `tp1:analysis-start:${id}`

export function queueAnalysis(id: string) {
  // Registration can return an existing case after an uncertain save. Never
  // re-arm a start already consumed in this tab.
  if (memory.get(id) === 'started') return
  try { if (sessionStorage.getItem(key(id)) === 'started') return; sessionStorage.setItem(key(id), 'pending') } catch { /* Memory fallback never retries after reload. */ }
  memory.set(id, 'pending')
}

export function claimQueuedAnalysis(id: string) {
  let value = memory.get(id)
  try { value = sessionStorage.getItem(key(id)) ?? value } catch { /* Same-tab memory fallback. */ }
  if (value !== 'pending') return false
  memory.set(id, 'started')
  try { sessionStorage.setItem(key(id), 'started') } catch { /* Server also prevents duplicate inference. */ }
  return true
}
