export function newThreadId() {
  return `web-${crypto.randomUUID()}`
}

export function formatHours(value) {
  const number = Number(value)
  if (!Number.isFinite(number)) return '0'
  const text = number.toFixed(2).replace(/0+$/, '').replace(/\.$/, '')
  return text === '' || text === '-0' ? '0' : text
}
