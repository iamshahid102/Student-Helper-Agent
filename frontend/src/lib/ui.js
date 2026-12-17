export function newThreadId() {
  return `web-${crypto.randomUUID()}`
}
